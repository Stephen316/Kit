# Research automation implementation steps

## A03-SqliteContentionRecovery

Owner: Codex Sol 6.1 implementation child, branch `codex/controller-ledger-contention`.
Scope: retain SQLite transactions through transient contention and preserve the original error diagnosis.
Dependencies: PR #554's asynchronous lease servicing and existing A03 ownership, lease, and accounting rules.
Delivery: [PR #561](https://github.com/TryUniCAD/Kit/pull/561), against `codex/automatic-evidence-retry`. Replacement: [PR #600](https://github.com/TryUniCAD/Kit/pull/600). Source #561 closed unmerged as superseded; its branch remains intact and its native project parent remains unidentified.
Status: In Progress. Live project synchronization failed with GitHub's GraphQL rate-limit error on both lookup attempts.
No live project status change is claimed.
Exit: real contention, commit, fencing, and slow-admission process evidence, current-head CI and configured review.
The four new process scenarios passed on Windows in 192.55 seconds at executable revision `a9d68b35c`.
The 33-second stress scenarios and installed CLI checks also passed.
Three additional supervisor fencing fixtures failed on Windows as disclosed in the evidence record.
The exact historical failure remains unverified because its error text was discarded.
The disposable reproduction and the repaired process boundary are recorded in [the change entry](../../Changes/Research/Controller/SqliteContentionRecovery.md).
PRs #557 and #559 retain their separate runtime-preflight and native-diagnostics scopes.
This task does not deploy changes, alter native acceptance, or claim a CAD decoding repair.

## A08-AutomaticEvidenceRepair

Owner: Codex implementation child on `codex/automatic-evidence-retry`. The current native checkpoint is separately owned by its metadata-wrapper coordinator; this task preserves that ownership and its store.
Status: In Progress; real evidence acquisition, fast repair retry and same-checkpoint controller admission verified. Delivery: [PR #554](https://github.com/TryUniCAD/Kit/pull/554), against PR #548's published branch. Replacement: [PR #600](https://github.com/TryUniCAD/Kit/pull/600). Source #554 closed unmerged as superseded; its branch remains intact and its native project parent remains unidentified.
Scope: pinned needs-evidence intake, existing broker acquisition receipts, cumulative-ledger repair retry, independent queues, weighted shared admission and authenticated controller-only checkpoint migration.
Dependencies: PR #548 at `fef2d22e44b9d1efe4ea78956f1a641c45e6b6d4`, trusted native executor `418054187812fcd21d275d172081b2cc7ef10eaa`, existing registered capture/REA profiles and retained catalogues.
Exit: shared process-planner evidence of request to acquisition to repair retry, actual new live investigator tool receipts, exact revision/process/ledger handoff, independent P1/P2 review and current-head publication gates.
Preserve all old histories: 195 original records plus 52 later imports establish a conservative baseline of 247; the latest local audit retains 357 records. The latest continuation adds three real priority-mode investigator decisions and one evidence-bound repair reservation after the earlier three metadata-only decisions. The exhausted original 24-action static allowance remains exhausted.
No feature-family completion, production semantics or CAD acceptance is established by this controller work.
Four registered Windows process scenarios passed through the shared planner, shard and completeness report at `ff6f2991c78ebf1974844096b85b70832bb11faf` in 288.3 measured test-seconds. They cover interrupted same-checkpoint migration with append-only reservation recovery, independent queues, late supplemental evidence and weighted multi-pool admission under memory/commit pressure. Independent scoped P1/P2 rechecks found no remaining concrete issue. Earlier repair process evidence covers consent, unusable evidence rejection, active/offline intake, duplicate charging, separate worktree staging and recovery of the same interrupted dispatch. Actual authenticated provider receipts include acquired evidence followed by a fast repair retry; the live outcome remains needs-evidence, with no decoder fix or held-out acceptance claimed. Native execution remains pinned separately at `c9e29c5a53a661d199a9ae291dc500d30fa35aee`; controller-only migration does not upgrade that native scheduler. Hosted CI and actual configured approval remain unavailable or pending.
The [sanitized proof](../../../re/automation/Investigator/EvidenceRepairAcceptance.json) retains exact revision and report digests.
Live controller `ff6f2991c78ebf1974844096b85b70832bb11faf` was admitted after graceful pause on 2026-12-09. Admission `ac282b1fedb0f697ccbd2ede0614df70a29379c46d64affd0fb9eeeed579e433` retains programme plan `485c9f37fcecd2b14163be45ebd8de2ea60825412428840ae91c23f1ca767c03` and unchanged native custody. All seven completed jobs remained byte-identical after pending-only resume. Live policy recorded useful attached native work alongside four decoder jobs; a separate new fractional-control investigator completed 15 fast decisions, with three unresolved deterministic correlations. This proves execution and custody, not a decoder fix or full simultaneous provider/native acceptance.
See [behavior and limitations](../../Changes/Research/Investigator/AutomaticEvidenceRepairLoop.md).

The continuation adds verified sparse source preparation recovery, caught-guard acquisition, historical scope attribution and durable qualification publication. Exact archived configurations recovered eight branch scopes outside the current ancestry, covering 60 prior decisions. Existing conservative exclusions remain intact. At `81742db6f3a67087ad644d4d8f45a11f25377812`, a distinct sealed discovery case produced affirmative guard receipt `19478c4a1c842a1a56bf2de0dbc3ebb2fce939e6ec3964c6087098c3281216a2` without changing the neutral decode. Together with approved source receipt `030951d953b3eee26a270f4959e608e7bf8b701ed8ee2e24b46caa0e015ee9a7`, it reached actual repair provider retry `4d063ce1420b1c03828408f449b6a1b44fe9e50afc0e90be0f5f81db0970051a`. Both provider paths used `--enable fast_mode` and `service_tier="priority"`, preserving the model and reasoning choices. The provider returned `needs_evidence`; an identical retry reused that result without another repair reservation. The investigator stopped at 20:00:51 UTC on 2026-12-09 with an explicit missing authenticated property-loader field-tracing capability. No decoder candidate or independent field rule was established. Native capture, decoder and provider overlap is not inferred from launcher or fixture processes; the separate native checkpoint remains under its wrapper coordinator's ownership.

## A08-InvestigatorLifecycle

Owner: Codex implementation child on `codex/investigator-lifecycle-context`.
Scope: durable bounded progress, additive operator objective admission and future proposal checkout materialization.
Dependency: PR #545 at `b44ace1dea2fde577e0c48030ca620ad14020544`.
Delivery: [PR #548](https://github.com/TryUniCAD/Kit/pull/548), against `codex/investigator-operator-boundary`. Replacement: [PR #600](https://github.com/TryUniCAD/Kit/pull/600). Current project readback: `PVTI_lADOFJcHKs4BtfoKzhPxK2I` is In Review and records the replacement and CodeQL blocker; earlier status observations are historical.
Status: checking; registered process verification passed. That earlier verification had no campaign admission or new live calls.
Native project item `PVTI_lADOFJcHKs4BtfoKzhPxK2I` is In Progress with the Codex agent and local runner.
Exit: real CLI migration, privacy, charge preservation, history and checkout evidence; current-head CI and actual configured approval.
The earlier read-only snapshot preserved the stopped parent campaign, native executor and 174 cumulative charges. The source PR subsequently records an authorized migration with three more decisions and 177 cumulative reservations, stopping on missing selected-contour, owner and region readback; it reports no new analyzer or native launches. The later automatic-evidence-repair audit separately records 357 reservations.
Read-only progress reconstruction recovered 41 completed receipts across five scopes and 30 distinct results, with zero index omissions.
SDK semantics, native acceptance, broader sketch qualification and merge-group acceptance remain unfinished.
Configured approval remains pending.
A separate external service reports an expired trial and no credits, and its code-owner report fails.
At source publication, PR CI had not supplied an overall aggregate; replacement current-head CI remains required.
Evidence: at `9f45286046edaf41cac342b905f046ee28a5d56f`, the shared planner/shard/report selection passed three process cases in 352.34 seconds.
The existing POSIX-only case was skipped on Windows; the completeness report passed for all four selected nodes.
Sixty retained fixture receipts survived ten upgrades, with seven rejected admissions, accepted migration, bounded tail paging and honest repeat stopping.
The [sanitized proof](../../../re/automation/Investigator/LifecycleAcceptance.json) records source and report digests, P1/P2 inspection and unchanged original state.
See [behavior and limits](../../Changes/Research/Investigator/DurableInvestigatorProgress.md).

## A08-RetainedOwnerOperator

Owner: Codex implementation agent on `codex/investigator-operator-boundary`.
Scope: source-pinned, authenticated retained owner evidence for the persistent investigator; the initial capability verification used no new analyzer or model execution.
Dependencies: PR #541, PR #542 `445c6db570163d7211cd3ececd5dbc35f7c5063c`, PR #543 `dfa84cefaf778aecc6b678272c84816cbe642b94`, and PR #544 `2c9fe40b09ccdcee2284fca683a5590dee8ec431`.
Delivery: [PR #545](https://github.com/TryUniCAD/Kit/pull/545) against the published PR #543 branch. Replacement: [PR #600](https://github.com/TryUniCAD/Kit/pull/600).
Status: local process evidence passed; current-head remote CI and configured approval remain unavailable or pending.
Exit: authenticated read-only broker contracts, preserved original 24-action combined budget and private state, process-boundary integration checks, and current-head publication gates.
Evidence: the registered process case passed in 31.71 seconds at `648dbafbdc21530bbdeb482b102b501935c87ac3`, with existing planner/report completeness. Nine retained protocol scenarios and twelve inventory scenarios passed. The real retained check returned 20 field projections, quarantined 14 receipts and preserved 3,980 private files.
That retained-evidence check launched no CAD, analyzer or model. Native CAD remains parent-owned.
The native project records this child In Progress with its Codex agent and local runner. Remote approval and CI still block completion.
The partial field candidates, active display-to-driving-parameter join, authored sketch relation state, native corroboration and broader conversion acceptance remain unfinished.
The source PR later records a live eight-decision scope using the authenticated moDisplayDistanceDim_c fixups dossier, returning three partial rows and preserving 174 cumulative pipeline charges without a new analyzer or native launch. Repeated historical inspection exposed a context carry-over gap; the rows do not establish a decoder fix or semantic qualification. The old retained boss receipt was resident-reader cancellation, not a depth decoder rejection.
See [retained owner evidence](../../Changes/Research/Investigator/RetainedOwnerEvidence.md).

## A08-InvestigatorLoader

Source #543 closed unmerged as superseded by [PR #600](https://github.com/TryUniCAD/Kit/pull/600); its branch remains intact and its native project parent remains unidentified.

Owner: Codex `/root` on `codex/investigator-loader-integration`.
Scope: connect the persistent investigator to independently authenticated, operator-bound local loader queries.
Dependencies: PR #541's investigator and PR #542's separate local loader capability.
Delivery: [PR #543](https://github.com/TryUniCAD/Kit/pull/543), stacked on PR #541. Replacement: [PR #600](https://github.com/TryUniCAD/Kit/pull/600).
Exit: source-bound host and CLI process checks, a verified real loader query and actual model-selected tool execution.
Current-head CI and configured approval remain separate delivery requirements.
Field tracing, decoder rules, native acceptance and portable conversion remain unestablished.
The [change entry](../../Changes/Research/Investigator/AuthenticatedLoaderQueries.md) records configuration and measured limits.
Checking: all twenty-nine process scenarios passed at `be866f686803eb19511ae4da044e1b4df9c49570`.
An actual model-selected current-build loader query passed independent host authentication, preserving all 145 pipeline charges. The source PR also records a retained-cohort smoke with five total controls, four discovery controls and one intentionally withheld control; that inventory does not establish field tracing or CAD acceptance.
Current-head CI, configured approval and separate field-tracing work remain unfinished.

## A08-ResearchInvestigator

Owner: Codex implementation child on `codex/research-investigator`; verified publishing account Stephen316.
Status: checking, dependent on [PR #540](https://github.com/TryUniCAD/Kit/pull/540).
Scope: persistent iterative research decisions through typed host tools, private evidence, isolated source proposals and independently verified decoder repair PRs.
Dependencies: retained native receipts, deterministic research pipeline, frozen native executor, existing controller ownership and explicit model authorization.
Delivery: [PR #541](https://github.com/TryUniCAD/Kit/pull/541). Native project item `PVTI_lADOFJcHKs4BtfoKzhPtEu4` is In Progress with OpenAI runner and the bounded implementation claim. Replacement: [PR #600](https://github.com/TryUniCAD/Kit/pull/600). Current project readback: `PVTI_lADOFJcHKs4BtfoKzhPtEu4` is In Review and records the replacement and CodeQL blocker; earlier status observations are historical.
Exit: revision-bound process checks and a real model decision with a completed host tool receipt; current-head CI and configured approval remain required.
Native resource: one frozen capture executor under existing exclusive host ownership; no P05 dispatch.
The prior 100 exhausted calls remain charged. New unlimited authorization requires a separate durable journal entry.
Loader analysis and unsupported native scalar readbacks remain explicit capability gaps. No production support or conversion acceptance is claimed.
Eleven process scenarios passed at `0ffd110474376e42d4a9e91bf1407cc170ca510f` in 139.73 seconds, including both parent P2 repairs, checked upgrades, and controller drift rejection.
The retained cohort check preserved 100 handles across two stores.
The actual model dispatched and completed three authenticated 17/29/43 mm controls; existing native evidence was reused after pause.
The recorded held-out correlation refuted four hypotheses. No confirmed format rule or native conversion acceptance is claimed.
All 112 reservations remain charged before the final in-place upgrade. The source PR subsequently records 19 live investigator decisions, reuse of three authenticated native cases and a stop on missing authenticated loader analysis; it reports no confirmed format rule, decoder edit or repair PR.
The [evidence receipt](../../../re/automation/Acceptance/ResearchInvestigator/Evidence.json) binds exact tested revisions and separate research stages.
Current runtime details remain in the local handoff and PR body.
At source publication, configured approval and CI were unavailable. Automatic approval rejected the native assignee mutation; no assignee was added. Replacement current-head CI and review remain required.
See [behavior and verification](../../Changes/Research/Investigator/TypedResearchInvestigator.md).

## A08-SharedRepairWait

Owner: Codex `/root` on `codex/shared-repair-wait`.
Status: checking, dependent on [PR #539](https://github.com/TryUniCAD/Kit/pull/539).
Scope: wait for competing shared repair ownership while native capture remains independent; interrupt through existing pause/stop and retain cumulative model reservations.
Delivery: [PR #540](https://github.com/TryUniCAD/Kit/pull/540). Replacement: [PR #600](https://github.com/TryUniCAD/Kit/pull/600). Current project readback: `PVTI_lADOFJcHKs4BtfoKzhPsQSw` is In Review and records the replacement and CodeQL blocker; earlier status observations are historical.
Exit: real-lock process evidence of native progress, zero calls while waiting, release/resume and pause behavior; current-head CI and configured review.
No native resource is needed for verification, and no new model allowance is authorized.
Ten process scenarios pass at `dd46a94004c33bdb909dc3b4e0a099151c21a108` in 207.17 seconds: three shared-lock scenarios and seven existing capture-priority scenarios.
Independent P1/P2 review found one stale-revision P2, corrected before verification; no remaining scoped P1/P2 was identified.
The original runtime completed all 27 qualification captures and reader requests without reader errors. Its saved repair snapshot was resumed after lock release without native recapture; it now records the distinct exhausted-call blocker.
All 100 approved provider requests are charged and all responses are `needs_evidence`; no semantic fix or portable/native conversion acceptance is claimed.
At source publication, remote Actions dispatch and the configured reviewer were unavailable; replacement current-head CI and review remain required. No merge readiness or extra AI allowance is claimed.
See [revision-bound evidence](../../../re/automation/Acceptance/SharedRepairWait/Evidence.json).

## A08-ReaderRecovery

Owner: Codex `/root` on `codex/solidworks-reader-recovery`.
Status: checking, dependent on [PR #538](https://github.com/TryUniCAD/Kit/pull/538).
Scope: validate native reports per bounded case, replay retained captures after reader tooling failures, and request restricted tooling proposals when automatic replay still fails.
Native resource: none for verification; retained SOLIDWORKS captures stay local.
Delivery: [PR #539](https://github.com/TryUniCAD/Kit/pull/539). Replacement: [PR #600](https://github.com/TryUniCAD/Kit/pull/600). Current project readback: `PVTI_lADOFJcHKs4BtfoKzhPrW9s` is In Review and records the replacement and CodeQL blocker; earlier status observations are historical.
Exit: process regression checks of oversized batches and unchanged rejection guards; saved-capture replay on the affected reports; isolated tooling proposal verification, shared call accounting and resume evidence; current-head CI and configured review.
The original failed catalogue, receipts and native source revision remain unchanged.
Automatic candidate execution is confined to a network-disabled qualification container; host source changes and native acceptance remain outside that recovery action.
Verification: six provider/verifier process scenarios passed at `c59b4b215551e327dc245b20ca42a3aa08e7a06c` in 85.62 seconds; all fifteen parser guard checks passed.
The retained replay at composed SDK/controller `2e3477e8ccf7ea3e0b5fa0f2ffd6dd18cb6f90bd` recovered all 50 verified cases and 464 archives without the metadata rejection; every archive remains semantically unresolved and native acceptance is not established.
Independent review found one P2 for unrelated reader errors being mislabeled recovered; the correction and unknown-diagnostic regression are in the tested revision. No remaining P1/P2 was identified in the retained-recovery review scope.
The user authorized applying the fix without waiting for the then-unavailable configured reviewer. At source publication, remote Actions dispatch returned HTTP 422; replacement current-head CI and configured review remain required.
The earlier native retry used composed runtime `418054187812fcd21d275d172081b2cc7ef10eaa`, selected only the twelve unverified cases, excluded the fifty verified cases, and retained only 41 remaining calls after the previous 59 charges.
All eleven existing capture-priority/serial-compatibility process scenarios also pass at the corrected revision in 233.55 seconds.
The source PR later records all twelve predecessor cases passing native capture and a 27-case qualification campaign across nine feature families, with overlap against predecessor offline decoding. Both runs shared the remaining 41-call ledger; P05 holdouts remained excluded.

## A08-CapturePriority

Owner: Codex `/root` on `codex/solidworks-capture-priority`.
Status: active implementation, tracked in the [UniCAD project](https://github.com/orgs/TryUniCAD/projects/1).
Project item: `PVTI_lADOFJcHKs4BtfoKzhPoWt8`, native status In Progress with the current agent claim.
Scope: overlap safe queued native capture with sealed-snapshot Codex repairs, preserving source pins, controls and cumulative call limits.
Dependencies: the scheduler and repair contracts in unmerged [PR #536](https://github.com/TryUniCAD/Kit/pull/536).
Delivery: [PR #538](https://github.com/TryUniCAD/Kit/pull/538), targeting that research branch. Replacement: [PR #600](https://github.com/TryUniCAD/Kit/pull/600). Current project readback: `PVTI_lADOFJcHKs4BtfoKzhPoWt8` is In Review and records the replacement and CodeQL blocker; earlier status observations are historical.
Exit: public process evidence of native/provider overlap, pause/resume and budget preservation; current-head CI and configured review; honest live deployment evidence.
Production CAD acceptance and unrestricted experiment generation remain separate requirements.
Verification: seven capture-priority and four serial-compatibility process cases pass at `bebc24d3fd90f6c10c9085bdf458c1447f8bd131` under the user's explicit local-test authorization.
The original native checkout and repair reservations are preserved by the live controller handoff. The source PR records live overlap of SOLIDWORKS and two repair model subprocesses, 50 native-verified samples, a remaining resident-reader metadata-limit failure and 59 charged needs-evidence results; it claims no verified repair proposal or portable conversion acceptance.
At source publication, GitHub rejected the remote audit because Actions was disabled; replacement current-head CI and configured approval remain required.
See the [revision-bound process reports](../../../re/automation/Acceptance/CapturePriority/Evidence.json).
See [behavior, usage and verification](../../Changes/Research/Supervisor/Catalogue/Scheduling/CapturePriorityScheduling.md).
## Capture recovery consolidation delivery

[PR #603](https://github.com/TryUniCAD/Kit/pull/603) consolidates the deliveries linked below while retaining their historical PRs and acceptance evidence. It is a partial delivery for `A08-CombinedCandidate`; the other owners and their separate work remain in place. The affected verified project items are `A08-CohortSelection`, `A08-CeilingRecovery`, `A08-KnownSignatureRecovery`, `A08-CombinedCandidate`, `A08-CATALOGUE-DESKTOP-STANDBY`, `A08-OwnedAttachRecovery`, `A08-RotAttachDiagnostics`, `A08-WrittenEditRoundTrip`, `A08-CustodyHandshake`, `A08c-ReopenModeComparison`, `B13-SW-PARALLEL-SEVEN-20261210`, `B13-CAPTURE-AUTOGATE-20261210`, `B13-REVOLVE-TRANSPORT-20261210`, `B13-REVOLVE-AXIS-20261210` and the bounded diagnostic contribution to `sw:family:revolve:cut-revolve`. Their existing statuses, dependencies and unfinished exits remain unchanged. The later known-recovery policy reclassifies non-exit registration observations instead of lowering the ceiling on them. The consolidation does not establish native acceptance or authorize deployment.

The historical delivery PRs #570, #571, #572, #573, #574, #576, #577, #578, #579, #581, #582, #583, #587, #588 and #596 were closed as superseded by PR #603; their source tips, original links and unfinished exits remain recorded. The integration uses #574 profile-only selection because its recorded canary refuted the mark-4 selection; #570 host fallback and dependency #569 remain intact. Fresh native verification remains required. The reopen comparison remains In Progress: eleven pairs, three independent fresh repeats and unresolved semantic evidence remain. Other source dispositions remain pending their task or parent mapping.

## A08-RotAttachDiagnostics

Task `A08-RotAttachDiagnostics` is In Progress, owned by the research diagnostic agent.
The parent owns project item `PVTI_lADOFJcHKs4BtfoKzhQSl_w` and links [delivery PR #578](https://github.com/TryUniCAD/Kit/pull/578).
Scope: passive retained-worker attachment diagnostics and evidence-based Run11 investigation, stacked on PR #577.
Dependencies: owned-process admission, existing source pins, and the coordinating launcher/oracle owner.
Exit: process checks, current-head CI and actual configured approval, followed by separately authorized successor deployment evidence.
Five process checks passed without starting CAD. The historical registration failure's underlying cause remains unproven.
The [procedure](../../../re/automation/Operations/CaptureGuard/RotAttachment.md) records measured memory, timing, diagnostic bounds and missing evidence.
Live capture, sealed cohorts, ledger, source pins and worker ceiling remain unchanged.

## B13-SW-PARALLEL-SEVEN-20261210

Owner: Stephen316 / operational implementation agent on `codex/future-seven-capture-20261210`.
Status: In Progress, verified on native project item `PVTI_lADOFJcHKs4BtfoKzhQNiCQ`.
Delivery: [PR #573](https://github.com/TryUniCAD/Kit/pull/573), stacked on [PR #570](https://github.com/TryUniCAD/Kit/pull/570).
Dependencies: the deployed combined capture pin, measured Run10 and Run11 group memory, serialized native ownership, and variant-gate compatibility.
Scope: future seven-worker host selection, the 7-to-5-to-3-to-incident-one startup ladder, and a 6 GiB projected reserve.
Run11 remains sealed at five workers.
The operator-authorized host and memory change does not alter native safety code or existing hard-stop settings.

Two local subprocess cases passed on native Windows with Python 3.14.
The exact-source runtime guard patch compiled against the deployed source.
Four hashed completed-batch utilization reports produce a conservative 1.021 GiB per-worker estimate with the 25 percent margin.
Seven workers therefore require 13.147 GiB free before launch, including the 6 GiB reserve.
Native seven-process concurrency and first-batch acceptance remain unmeasured.
Exit: a verified idle-boundary handover, unchanged Run11 custody, seven concurrent native processes, free memory at least 6 GiB, and measured first-batch acceptance.
Current-head review, CI, and merge-queue acceptance remain separate publication requirements.
The parent B13 pilot and production conversion acceptance remain unfinished.

See [seven-worker admission](../../Changes/Research/Operations/SevenWorkerAdmission.md).

## B13-CAPTURE-AUTOGATE-20261210

Owner: Stephen316 / delegated Codex implementation on `t3/guard-auto-gate`. Status: checking.
Scope: native per-variant batch acceptance, cooperative admission without stopping decoder pools,
boundary supersession and serialized repair-canary scheduling. Delivery is [PR #572](https://github.com/TryUniCAD/Kit/pull/572), stacked on PR #570;
PR #571's separate thin/transport repair and its native canary retain their existing ownership.
Dependencies: the pinned controller/native batch pipeline, three/five-worker host policy,
fix-bearing canary pins, and natural draining of cohorts whose immutable source lacks the handshake.
Project item `PVTI_lADOFJcHKs4BtfoKzhQM62Y` is In Progress; source pins and sealed active cohorts are unchanged.
The subprocess/filesystem smoke passed admission, decoder continuity, batch token restart,
zero-open-attempt/zero-native switching, canary acceptance/revocation and tamper refusal.
Exit: current-head process checks, configured approval and CI evidence, with live deployment and
native canary acceptance recorded separately. No live guard, native process or cohort was modified.
See the [change](../../Changes/Research/Operations/CaptureVariantAcceptanceGate.md) and
[stopped-guard deployment draft](../../../re/automation/Operations/CaptureGuard/README.md).
The parent B13 pilot, CAD acceptance and production support boundary remain unfinished.

## B13-REVOLVE-TRANSPORT-20261210

Status: In Progress. Owner: Codex implementation worker on `codex/revolve-thin-roundtrip`.
Scope: outward thin-revolution arguments and exact compiled edit transport in the research catalogue.
Dependencies: [PR #570](https://github.com/TryUniCAD/Kit/pull/570), existing typed capture pipeline, and separately allocated native oracle access.
Delivery: [PR #571](https://github.com/TryUniCAD/Kit/pull/571), stacked on PR #570. Project item `PVTI_lADOFJcHKs4BtfoKzhQMq5I` was read back as In Progress.
Exit: local compiler/process evidence, prepared native canary, scoped publication and explicit native acceptance limits.
Full repair acceptance requires fresh native controls, geometry, feature history, independent edits, restoration and saved reopen.
Local Windows verification passed 209 process and registered-interop checks in 343.78 seconds without CAD startup.
See the [findings](../../../re/solidworks/authoring/RevolveThinTransport.md).
The project card was subsequently verified In Review. The follow-up on
`codex/catalogue-thin-revolve-direction` depends on [PR #603](https://github.com/TryUniCAD/Kit/pull/603).
It corrects the verifier's outward-wall direction using the retained native
readback. The [change record](../../Changes/Research/Capture/ThinRevolveReadback.md)
describes the offline replay and remaining fresh-control acceptance.
Run10, its ledger, source pin, live guard and running processes remain unchanged.
Production support and B02–B05 remain unfinished.

## B13-REVOLVE-AXIS-20261210

Owner: Stephen316 / Codex implementation agent. Status: checking.
Delivery: [PR #570](https://github.com/TryUniCAD/Kit/pull/570), on `codex/revolve-axis-selection`.
Dependencies: the existing typed catalogue pipeline, the serialized licensed oracle, the deployed combined pin and [PR #569](https://github.com/TryUniCAD/Kit/pull/569).
Scope: explicit revolution axis selection, a five-to-three fallback policy and an approved non-cut capture handover.
The valid cut height domain remains accepted. Native causal sufficiency of the selection correction remains unproven.

The read-only incident audit found cuts in all nine queued capture batches.
The original batch exhausted three unsuccessful attempts.
Its source, sealed files, definitions, hashes and accounting remain preserved.
The successor contains 43 two-direction, 43 thin and 42 midplane cases on the original deployed source pin.
The operator approved a boundary-only handover after the active native attempt drained.
Five simultaneous native processes were observed after startup, with free memory above the requested 4 GB floor.
The first successor capture batch completed on attempt one, followed by another capture and dependent decoder execution.
The minimum sampled free memory was 10.37 GiB during the first batch.

Local evidence: 202 process and registered-interop compilation checks passed, plus one subprocess/filesystem host-ladder check.
The cut native canary is prepared and unlaunched. Current-head configured approval remains unavailable.
Exit: controlled native cut authoring, geometry, feature history and independent edits pass on the delivered source.
Publication still requires current-revision CI, configured approval and separate queue acceptance.
The parent B13 pilot and production conversion acceptance remain unfinished.

See [axis evidence](../../../re/solidworks/authoring/RevolveAxisSelection.md), [axis change](../../Changes/Research/Operations/RevolveAxisSelection.md) and [host policy](../../Changes/Research/Operations/CaptureHostFallbackLadder.md).
PR #580 closed unmerged as superseded by #601; its exact tip and evidence remain in #601 and #603, and historical attribution remains open. This is not implementation acceptance.

Capture operations replacement: [PR #601](https://github.com/TryUniCAD/Kit/pull/601) retains the source histories and original delivery evidence for A08c-SolidWorksStartupObservability, A08-DecodeDeadlinePersistence, A08c-CircleDriving, B13-SW-GUARD-RECOVERY-PARALLEL-20261210 and A08a-StaleLeaseDiagnostics. Their existing owners, dependencies, outstanding evidence and source PR links remain in force. Project task mappings for #559, #562 and #569 remain unverified. The #564 and #565 task cards link #601 and retain their In Progress statuses and owners.

## A08-DecodeDeadlinePersistence

Task `A08-DecodeDeadlinePersistence` is active, owned by Codex Sol 6.1 on `repair/catalogue-deadline-sol`.
Scope: profile copied sealed decoder inputs and avoid redundant Windows artifact synchronization while preserving integrity and new-artifact durability.
Dependencies: current main `218701b09e38ac8832d59273a0183dc17b3a5c55`, pinned incident runtime `c4978ddfe85e8b1dd61dfaa341481dee37b2cf54`, and independently retained captures.
PR #554 owns cache/source preparation; PR #561 owns SQLite contention recovery.
PRs #557, #559 and #560 retain their separate preflight, startup diagnostics and property-reader work.
Original delivery [PR #562](https://github.com/TryUniCAD/Kit/pull/562) closed unmerged as superseded by [PR #601](https://github.com/TryUniCAD/Kit/pull/601), with the [change entry](../../Changes/Research/Controller/VerifiedArtifactReuse.md) and [evidence record](../../../re/automation/Acceptance/DecodeDeadline/ArtifactReuseEvidence.json).
Exit: real controller intake checks, byte-identical affected and held-out neutral outputs, measured duplicate synchronization avoidance, current-head CI and configured approval.
Historical attribution of the live deadline stops and successful supervised deadline replay remain separate unfinished requirements.
Project synchronization: field lookup succeeded, but paginated task lookup and retry returned the GitHub GraphQL rate limit before a native In Progress update could be verified.
No live store, process, source pin, settled receipt, deadline or qualification was modified.
The production support boundary and roadmap milestones are unchanged.

## A08a-StaleLeaseDiagnostics

Owner: Codex research sub-agent. Scope: passive renewal timing and delayed-loop stack samples for two historical stale-lease incidents. Dependencies: existing A03 ownership and lease fencing and A08a supervision. Delivery: [PR #580](https://github.com/TryUniCAD/Kit/pull/580); replacement [PR #601](https://github.com/TryUniCAD/Kit/pull/601) retains this scope, and [PR #603](https://github.com/TryUniCAD/Kit/pull/603) also contains its source history. Exit: process-boundary diagnostics, current-head CI and configured review; historical blocking cause remains unproven. No live capture or pinned source was changed. Related SQLite contention work remains separate in [PR #561](https://github.com/TryUniCAD/Kit/pull/561).

The [change entry](../../Changes/Research/Supervisor/Runtime/PassiveLeaseTiming.md) describes the diagnostic limits. Initial project lookup failed because the GraphQL query was rejected. The corrected lookup located the organization project; diagnostic card `PVTI_lADOFJcHKs4BtfoKzhQUaoQ` was set to In Progress and its live status was verified.

## A08-WrittenEditRoundTrip

Task `A08-WrittenEditRoundTrip` is active, owned by the Codex implementation child on `codex/written-edit-roundtrip-sol`.
Scope: exact binary64 transport through SOLIDWORKS authoring JSON, with unchanged comparison and native measurement requirements.
Dependencies: the existing recipe compiler, Windows Framework capture sources and source-pinned future cohorts.
The parent owns project 1 card `claim:A08-WrittenEditRoundTrip:fdf9e64e`, read back as In Progress.
Delivery: [PR #581](https://github.com/TryUniCAD/Kit/pull/581), a separate normal PR against `origin/main`.
Exit: recorded-case replay, random binary64 process coverage, current-head PR checks and configured approval.
Merge-group acceptance remains deferred without an authorized merge request.
The local process replay passes 28 recorded mismatches, including all 14 originally requested cases, and 532 previously matching values.
No current capture, ledger, sealed configuration, receipt or pinned checkout is modified.
The fix takes effect only for future cohorts on a new source pin.
Implementation `fa293429863ee4c2c28a597c30efb75c7e91731c` passed the local replay and gates; current-head remote CI and review remain pending.
The read-only Run12 archive replay preserves 128 complete measurement records, including 71 accepted and 57 rejected validator outcomes.
Remote readiness is blocked: GitHub rejected the authorized review dispatch with HTTP 422 because Actions is disabled for this repository.
Current-head CI and configured approval are unavailable until Actions is restored; local replay does not replace these gates.
See the [change and verification scope](../../Changes/Research/Capture/WrittenEditRoundTrip.md).

## Status and ownership

Task `A08-ReaderClaimRecovery` is active, owned by the Codex implementation worker on `t3/reader-claim-recovery`.
Scope: prevent one cancelled resident-reader claim from failing healthy queued decodes. Dependencies: the existing resident catalogue reader and supervisor claim gates. No native resource is claimed.
Delivery is [PR #575](https://github.com/TryUniCAD/Kit/pull/575). Implementation `d402efa03d24f8f2fb7fa426dbdb6fff30febfb7` passed the failing-before process reproduction and native Windows claim/client/budget gates recorded below. Current-head configured review remains required; lease-expiry diagnosis and CAD semantic qualification remain separate.
The project owner set canonical card `PVTI_lADOFJcHKs4BtfoKzhQPjzk` to In Progress; live readback hit the GraphQL rate limit and remains pending. Duplicate draft `PVTI_lADOFJcHKs4BtfoKzhQPhz8` was created concurrently; no deletion or ownership override was performed.
The [change entry](../../Changes/Research/Readers/Sessions/ResidentClaimRecovery.md) records the local process evidence. No live campaign, pinned checkout or settled ledger record is modified.
## Status and ownership

Task `A08c-CircleDriving` is active, owned by the circle repair implementation agent on `fix/recipe-circle-driving-20261210`.
Scope: guard typed circle creation and explicitly drive fractional diameters while retaining strict measurement.
Dependencies: failure pin `9c6c94170f85c32bc5d7bcc4adb4733dac39a6a3`, original Run04 receipts, and an exclusive native replay window.
The [project card](https://github.com/orgs/TryUniCAD/projects/1?pane=issue&itemId=335939062) records its scoped owner and verified In Progress status.
Original delivery [PR #565](https://github.com/TryUniCAD/Kit/pull/565) closed unmerged as superseded by [PR #601](https://github.com/TryUniCAD/Kit/pull/601); measured native replay remains pending.
Exit: local Windows process and interop compilation checks, configured review, and fresh native replay of both failures with unchanged tolerance.
Native replay is held while the live capture owns SOLIDWORKS. No live run or pinned checkout is changed.
The [change entry](../../Changes/Research/Workers/SolidWorks/Authoring/RecipeCircleDriving.md) records the evidence limits.
All 209 selected local Windows checks passed. The three decimal cases also passed the shared shard completeness check.
The exact native snap or relation mechanism remains unproven; production conversion acceptance remains open.

Task `A08c-SolidWorksStartupObservability` is active, owned by Codex on
`codex/solidworks-startup-observability`. Scope: retain bounded native streams,
held-process startup exit evidence and matching Windows events for catalogue
attempts. It depends on the existing desktop admission, ownership and recovery
controls. Original delivery [PR #559](https://github.com/TryUniCAD/Kit/pull/559) closed unmerged as superseded by [PR #601](https://github.com/TryUniCAD/Kit/pull/601). Exit requires
process-boundary evidence, current-head CI and configured review; live native
failure evidence remains pending. The project card lookup was retried but the
GitHub API rate limit prevented inventory and status verification. This work does not claim a
startup repair or CAD acceptance. See [startup observability](../../Changes/Research/Supervisor/Catalogue/SolidWorksStartupObservability.md).
The sketch source PRs [#546](https://github.com/TryUniCAD/Kit/pull/546),
[#547](https://github.com/TryUniCAD/Kit/pull/547),
[#549](https://github.com/TryUniCAD/Kit/pull/549),
[#550](https://github.com/TryUniCAD/Kit/pull/550), and
[#551](https://github.com/TryUniCAD/Kit/pull/551) are closed unmerged as
superseded by [PR #599](https://github.com/TryUniCAD/Kit/pull/599). Their exact
source tips are ancestors of replacement `d2987f21f5581c799734202f70e5018ddb5624ec`,
and each source PR records its tip and replacement. The source branches and
original evidence remain intact. Closure does not complete the task exits below,
qualify native identity or establish CAD acceptance. The native parent project
item has not been identified; no project status change is claimed.

Task `A08c-NativeSketchOwnerScope` is checking, owned by the Codex implementation worker
on `codex/native-sketch-owner-scope`. Scope is direct native sketch owner-feature
metadata and offline protocol validation. Dependency is PR #549 at
`bc9eec2be1b45c5c8e16e6fc442034bb62e1c7e6`; its experiment and strict refusals remain intact.
Delivery is the separate normal [PR #551](https://github.com/TryUniCAD/Kit/pull/551) (included in [replacement PR #599](https://github.com/TryUniCAD/Kit/pull/599)). Exit requires exact installed
interop compilation, shared-suite process coverage, final source pins and requested
configured review. Parent alone owns native dispatch and project synchronization.
No capture, model, analyzer or campaign ledger action is authorized for this child.
Archive binding, decoder semantics, CAD acceptance, hosted CI and actual approval
remain unqualified. See [the owner scope guide](../../../re/automation/Acceptance/SketchIdentity/OwnerScope.md).

Task `A08c-SketchCreationOrder` is active and natively unqualified.
The Codex implementation worker owns `codex/sketch-creation-order-controls`.
Parent retains the native oracle and project In Progress state.
Scope is a separately registered pair of independently API-authored P03 line-loop parts.
Their intended geometry, dimensions and explicit relations match while line creation order changes.
Optional reversal is a declared additional factor.
Dependency is PR #547 at `fe1ac390845b1b192a026cd4dcf6b73e62f410e2`.
Delivery is the separate normal [PR #549](https://github.com/TryUniCAD/Kit/pull/549) (included in [replacement PR #599](https://github.com/TryUniCAD/Kit/pull/599)).
Exit requires source pins, compile/process evidence, P1/P2 inspection and current-head CI and configured approval.
Parent-only native dispatch, archive binding and all broader identity controls remain separate.
See the [registration](../../../re/automation/Acceptance/SketchIdentity/CreationOrder/Registration.json),
[operator guide](../../../re/automation/Acceptance/SketchIdentity/CreationOrder/README.md) and
[change entry](../../Changes/Research/Readers/Sketch/SketchCreationOrderControls.md).
No original campaign, ledger charge or exhausted OwnerTrace attempt changes.
Remote project synchronization remains parent-owned and is not claimed by this implementation worker.

Task `A08c-SketchIdentityCorrelation` is active and unqualified, owned by the Codex
research worker on `codex/sketch-identity-correlation`. Scope: offline verification
and sanitized comparison of parent-authenticated retained P03 identity inventories
and typed archive nodes. Dependency: PR #547 at
`fe1ac390845b1b192a026cd4dcf6b73e62f410e2`, which includes PR #546's findings;
decoder `418054187812fcd21d275d172081b2cc7ef10eaa` remains separately pinned.
Delivery: normal [PR #550](https://github.com/TryUniCAD/Kit/pull/550) (included in [replacement PR #599](https://github.com/TryUniCAD/Kit/pull/599)). Exit: source-bound measured
findings, process-boundary correlation checks through the existing suite, exact next
falsifiable probe, current-head CI and configured review. See the
[findings](../../../re/automation/Acceptance/SketchCorrelation/Findings.md) and
[change entry](../../Changes/Research/Readers/Sketch/SketchIdentityCorrelation.md).
Parent owns native execution and the project child; synchronization of this
bounded sub-scope is requested, not claimed complete. Creation-order authoring is
separately owned. No production support, ledger or OwnerTrace state changes.

Task `A08c-SketchIdentityInventory` is active and unqualified, owned by the Codex
implementation worker on `codex/sketch-identity-executable`; parent owns the native
oracle. Scope: retained discovery native identity inventory through the existing
controller/capture protocol, without production decoder changes. Dependencies are
PR #546 at `40b3b537d80a57d2f27f4e6d461ce172d082b450`, PR #545 at
`b44ace1dea2fde577e0c48030ca620ad14020544`, authenticated retained discovery
selection and parent admission of a new source-pinned native executor. Delivery
is [PR #547](https://github.com/TryUniCAD/Kit/pull/547) (included in [replacement PR #599](https://github.com/TryUniCAD/Kit/pull/599)). Exit requires compile/process evidence, independent P1/P2
inspection, current-head CI and configured approval. Parent independently measured
the retained inventory, a fresh-process repeat and a saved parameter-edit pair at
the source above. The full identity bijection remains unqualified. See the
[registration](../../../re/automation/Acceptance/SketchIdentity/Registration.json)
and [change entry](../../Changes/Research/Readers/Sketch/SketchIdentityExperiment.md).
The parent native project child remains In Progress; no separate remote project
state change or native conversion acceptance is claimed here.

Task `A08c-SketchPromotion` is active and unqualified, owned by Codex on
`codex/sketch-state-contract`. Its scope is offline diagnostic automation and
the complete constrained-line-ring semantic contract. Delivery is a separate
normal [PR #546](https://github.com/TryUniCAD/Kit/pull/546) (included in [replacement PR #599](https://github.com/TryUniCAD/Kit/pull/599)), with scope recorded in the [research findings](../../../re/automation/Acceptance/SketchPromotion/Findings.md).
Dependencies are decoder `418054187812fcd21d275d172081b2cc7ef10eaa`, bounded
SketchG2Decode evidence, retained discovery inputs and the parent-owned native oracle.
The [experiment register](../../../re/automation/Acceptance/SketchPromotion/Experiments.json)
names exact missing semantic and identity evidence. Exit requires complete
loader authority, independent retained and sealed checks, and atomic preservation
of dimensions, relations and regions. Four fresh offline processes reproduced
the guarded refusal on two discovery inputs without changing their document hashes.
No production grammar, native acceptance, original166 charge or exhausted24-action
OwnerTrace state changed. Hosted checks, configured approval and queue acceptance
remain unavailable or unexecuted. See the [change entry](../../Changes/Research/Readers/Sketch/SketchPromotionDiagnostics.md).

Catalogue replacement status, 2026-12-05: PRs #474, #475, #478, #479, #480, #483, #487, #488, #489 and #490 are closed as superseded by [PR #529](https://github.com/TryUniCAD/Kit/pull/529). Their exact original base/head scopes were audited in combined source `6ce8b2a6d54edd7c10a788933709da852d2a7028`; all original branches and evidence remain intact. The [source union and closure readback](../../../re/automation/Acceptance/CatalogueLifecycleIntegration20261205/SourceUnion.json) records each retained branch, closure time and overlapping feature resolution. This current replacement status supersedes historical open-PR observations below for those delivery scopes. Original owners, native qualification limits and unfinished requirements carry forward; closure is not merge or feature completion.

The recorded combined source passed all applicable PR checks and received a 5/5 scoped code assessment without findings; draft status prevented actual approval. PR #529 is now ready for review. Fresh checks and actual configured approval on its final metadata head, complete merge-queue acceptance, and the separately recorded native acceptance obligations remain required. PRs #484, #485 and #486 remain separate with their unmerged prerequisites; the builder stack remains separate.

Task `A08c-SolidWorksPrimaryFailure` is active, owned by Codex on `codex/catalogue-primary-failure`.
Scope: preserve build and units failures through document cleanup, with separate cleanup diagnostics.
It depends on the configured capture and diagnostic recorder in PR #478 at `7348c47b6b4d5e359f9dda5ed78a5c4e94723a8c`.
Delivery is [PR #489](https://github.com/TryUniCAD/Kit/pull/489), based on that diagnostic branch.
Exit requires compiler/process evidence, receipt inspection, current-head CI and configured review.
The complete capture compiled and the existing diagnostic process check passed in 3.70 seconds at `f492f728d54eed1654a4b4318cd30d9dd3f52e1e`.
The parent native owner retains the active oracle. Native reproduction remains pending until its workload drains.
The [change entry](../../Changes/Research/Encoder/Desktop/SolidWorksBuildFailurePreservation.md) links the hashed CF3 diagnosis.
Native crash prevention and conversion acceptance remain open.

Task `A08c-SolidWorksFailureDiagnostics` is complete at its bounded diagnostic scope, owned by Codex on `codex/catalogue-failure-diagnostics`.
Scope: failed-phase receipt publication and preservation of original exceptions through native preference cleanup.
It depends on the desktop batching delivery in PR #474.
Delivery is [PR #478](https://github.com/TryUniCAD/Kit/pull/478).
Exit requires compiler-bound failure receipts, current-revision CI and configured review.
The compiler-bound process check passed without starting SOLIDWORKS at `099467b6e4f1448599c8991129f7311945348122`.
That revision passed all applicable PR checks and received configured approval [6197925730](https://github.com/TryUniCAD/Kit/pull/478#pullrequestreview-6197925730).
Native diagnosis remains open. This diagnostic result does not establish a repaired native API failure or conversion acceptance.
The PR remains open; final documentation-head CI and review precede project closure. Queue acceptance remains deferred.

Task `A08c-SolidworksProgrammeDefaults` is active, owned by Codex on `codex/explicit-root-run-defaults`.
It depends on PR #468 and changes only modern programme startup defaults.
The scope preserves explicit-root preset bypass, legacy routing, source batches and durable controls.
Automatic desktop authoring uses a private fresh-process host copy; explicit hosts retain precedence.
Four disposable catalogue process checks and ten installed CLI cases passed at `c307264803814e45d9a15dff4157aff83c42b21b`.
The installed cases include real offline chunk continuation and durable stop.
No native application was launched for these checks.
The exit requires installed-command process evidence, current-head CI and configured approval.
The live project draft `A08c-SolidworksProgrammeDefaults` records Codex and Local Codex with In Progress status.
Delivery is [PR #473](https://github.com/TryUniCAD/Kit/pull/473), stacked on PR #468.
Current-head CI and configured approval remain pending; merge-group acceptance is deferred.
See [the change entry](../../Changes/Research/Encoder/Desktop/SolidworksProgrammeNativeDefaults.md).

Task `A08c-SolidWorksFailureDiagnostics` is checking, owned by Codex on `codex/catalogue-failure-diagnostics`.
Scope: failed-phase receipt publication and preservation of original exceptions through native preference cleanup.
It depends on the desktop batching delivery in PR #474.
Delivery PR is pending publication.
Exit requires compiler-bound failure receipts, current-revision CI and configured review.
The local process check passed without starting SOLIDWORKS. Native diagnosis remains open.
See [failed-phase diagnostics](../../Changes/Research/Encoder/Desktop/SolidWorksFailureDiagnostics.md).

Task `A08c-SolidworksContinuousProgramme` is checking, owned by Stephen316 through Codex.
Delivery is [PR #468](https://github.com/TryUniCAD/Kit/pull/468), depending on the desktop batching delivery in PR #466.
Scope: continuous catalogue dispatch, at most 60 cases per chunk, automatic continuation, draining, durable controls and sealed receipts.
Exit requires real controller proofs, licensed native dispatch, current-revision CI and configured approval.
Source `0f151e86505684667b610f03a4f25ca50dbb7fd9` completed automatic 60-case and two-case chunks in 3,397.303 seconds.
All 62 samples passed fresh-process native verification; all 62 decodes remained unresolved.
The programme stopped as `blocked` without an empty third native chunk.
The [run record](../../../re/automation/Acceptance/SolidworksCatalogue20261204/FreshRun.json) preserves revision-bound receipt and report digests.
The [change entry](../../Changes/Research/Encoder/Desktop/ContinuousSolidworksProgramme.md) states the remaining acceptance limits.
The observation does not close A04c or native conversion acceptance.
Conflict maintenance: T3 Code Codex /root on `fix/pr468-conflicts-20261205` integrates base
`43175c80b7f2fe2c846f7b23a253607ecaaea519` into head `ca46f2a938fa9f62cb747be87ba2b544798dcebb`.
Only generated planning outputs conflicted; source behavior and existing ownership are preserved.
Native project synchronization remains unavailable without `read:project`; no native acceptance was rerun.
Control-path repair: jdharcourt, T3 Code Codex `/root` on `fix/pr468-conflicts-20261205`, permits pause/stop draining after checkout revision drift while retaining plan-root/schema checks and strict resume/new-chunk pins. Three real Git/process integration checks passed locally without CAD; current-head CI, configured review and queue acceptance remain pending.

Reader-evidence repair: Codex on `codex/pr468-catalogue-repair-20261205` retains task `A08c-SolidworksContinuousProgramme` and delivery PR #468.
The installed reader-session probe validates programme evidence and reads the controller and resident reader artifacts below `Catalogue`.
The [repair entry](../../Changes/Research/Encoder/Desktop/CatalogueReaderProgrammeEvidence.md) records failed candidate `865d4448c3d71a41e6aee15eb2cf619bb9c606eb` and the source contract.
Exit still requires current-head CI, configured approval, and fresh merge-queue acceptance; native acceptance was not repeated.
Conflict follow-up integrates base `e5da87f8278de6ef42816b4a0abce9c71fdc6137`, preserving both task ownership records and regenerating their planning views.
Queue security follow-up retains the same task and owner: the [filelock upgrade](../../Changes/Ci/Dependencies/FilelockSecurityUpgrade.md) repairs candidate `04a53d8865b6f1c3e7c2a26a84e6a7d69a9d4764`; fresh CI, configured approval, and queue acceptance remain pending.

Queue process follow-up retains that ownership after candidate `85c94f406fa927df13109c8738fe875d0368912c` failed reader identity and supervisor learning scenarios.
The [reader evidence entry](../../Changes/Research/Encoder/Desktop/CatalogueReaderProgrammeEvidence.md#retained-reader-lifetimes) records immutable chunk-reader validation and the inherited fixture-lease hazard, with diagnostic limits.
Fresh configured approval, current-head CI and both scenarios on a new accepted queue candidate remain required.

Task `A08c-RecipeModeStatus` is active, owned by Codex on `codex/catalogue-semantic-clusters`.
Scope: classify sealed catalogue gaps and distinguish reserved capture modes from unavailable native builders.
Dependencies are the existing written specifications, builder registry, execution mode guards and immutable 62-sample receipts.
Delivery is [PR #491](https://github.com/TryUniCAD/Kit/pull/491). The native owner retains the oracle and shared host coordination.
Exit requires the unchanged 62-case plan, planner/controller process checks, current-head CI and configured approval.
The plan-only process exited zero in 20.7786932 seconds with all 62 identities and canonical cases unchanged.
Seven reserved entries use six existing recipe families; no new native builder or semantic qualification is claimed.
The [change entry](../../Changes/Research/Supervisor/Catalogue/Planning/ReservedRecipeModes.md) links exact cluster counts and recorded prerequisites.
Remaining integration checks await the shared host handoff. B02–B05 and all CAD acceptance requirements remain open.

Task `A08c-SolidWorksVerifyDispatch` is active and owned by the reader
verification swarm on `codex/solidworks-native-com-accessors`.
Delivery is [PR #405](https://github.com/TryUniCAD/Kit/pull/405).
It depends on the pinned P03 control, SOLIDWORKS 2026, and the native reader
verifier. The scope is late-bound member access, native sketch transforms, and
part selection and save argument marshaling.
Exit requires healthy bracketing controls, a measured candidate and saved edit
readbacks, and current-revision CI and configured review. At `f932864cbd`, both
controls, the P03 12 mm candidate, and three independent edit and reopen
measurements passed. Decoder comparisons still reported 52 semantic gaps.
The [change entry](../../Changes/Research/Workers/SolidWorks/Verification/SolidWorksVerificationDispatch.md)
retains the acceptance boundary. B02 and editable conversion stay open.

Task `A08c-SolidWorksOpenRetry` is checking, owned by Codex on `codex/solidworks-open-retry`.
Startup recovery is complete within the measured scope. Forced part-open failure and configured review remain open.
Scope: three bounded startup and part-open attempts, retained failure evidence and separate native stage measurements.
It depends on continuous capture delivered by [PR #288](https://github.com/TryUniCAD/Kit/pull/288).
Delivery is [PR #288](https://github.com/TryUniCAD/Kit/pull/288), merged as `ba0c2ef00e59043f91a51171409c0e91ecf2f8cf` on 2026-11-26.
Exit: native compilation, bounded launch rejection, recovered native startup, measured stages and current-revision CI and review.
See [retry and timing behavior](../../Changes/Research/Supervisor/Catalogue/SolidWorksOpenRetriesAndTiming.md).
At `d36d7d4806`, the injected first startup exit recovered on attempt two, two P03 batches shared the new process, and same-file independent-process measurements matched.
The merged delivery head passed current-revision CI (maintainer approval by jdharcourt; configured bot approval absent); a forced part-open failure was not induced.

Task `A08c-ContinuousSolidWorks`, owned by Codex on `codex/solidworks-capture-batching`, is checking.
Persistent capture and decoder overlap passed their recorded measurements. Configured review remains open.
It depends on the shared batch preparation, existing measured readback and the serial native resource.
Scope: persistent capture, document close/reopen verification, independent decoder dispatch and retained owner generations.
Delivery is [PR #288](https://github.com/TryUniCAD/Kit/pull/288), merged as `ba0c2ef00e59043f91a51171409c0e91ecf2f8cf` on 2026-11-26.
Exit: consecutive same-process native batches, same-file fresh-process comparison, decoder overlap, recovery checks and current-revision CI and review.
See [continuous SOLIDWORKS capture](../../Changes/Research/Supervisor/Catalogue/ContinuousSolidWorksSession.md).
The `5c3ae3810c` native comparison matched P01/P03/P04 same-file measurements across routine and fresh processes.
The `18d72e23ee` controller run completed four jobs, overlapped decoding with capture and preserved receipts across resume.
Broader feature qualification remains open.

PR #288's merge and the steps it delivered are reconciled in the [register correction entry](../../Changes/Research/Automation/AutomationRegisterMergeReconciliation.md).

PR #158 is based on main `5299eb2ffa5c287c93008bd221df6af2c2f9eb5b`. Its follow-on phase commits carry the remaining non-DLL work from the original PR #94 checkpoint `fb723e0a920b4d03ad2d5635882860b800a9b61c`. The entries below record the original programme and its revision-bound evidence. The licensed restart, native qualification, supplemental Fusion handoff, pending CI batch authority and two-week pilot retain their open exit criteria.

This register belongs to the [neutral-first plan](AutomationPlan.md).

## A16-ReaderWriterSwarm: reader and writer implementation

Task `A16-ReaderWriterSwarm` is active from 2026-12-01.
The owner is Codex session `01a2312a-51f2-7e61-8a76-99cd097a511f`, with OpenAI as runner.
The user authorized implementation with three worker chats and three subagents per worker.
All nine subagents use `gpt-6.2-sol` with medium reasoning.

| Child                  | Scope                                                                                                               | Owner session                          | Dependencies                                          | Exit condition                                                                                                                                       |
| ---------------------- | ------------------------------------------------------------------------------------------------------------------- | -------------------------------------- | ----------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------- |
| SwarmSolidworksClosure | Complete the selected saved-part semantic and generative-writer increments without duplicating existing deliveries. | `01a23132-f692-7e31-8f06-65199d49523b` | A04c, A12, current SOLIDWORKS evidence and scoped PRs | Complete source-owner rules, public SDK integration, held-out rule checks and independently measured editable output for each claimed increment.     |
| SwarmFusionClosure     | Complete the selected Fusion semantic-reader and source-free writer increments.                                     | `01a23133-1074-7432-8cfd-fad42ae14a55` | A05c, A11, PRs #396, #397 and #406                    | Complete portable feature definitions, coherent generated state, SDK/CLI compatibility and independently measured output for each claimed increment. |
| SwarmSharedClosure     | Repair shared graph correspondence, SDK/CLI publication and native verification boundaries.                         | `01a23133-3809-7da0-97f0-943cd6292b52` | A03, A06, A08, A13 and both vendor increments         | Real public-process verification, preserved destinations on refusal and exact candidate/control lifecycle evidence.                                  |

The workers retain the original host and working root.
Each repository-changing agent uses its own isolated worktree.
The shared worker's native owner alone controls the swarm's CAD application measurements.
On 2026-12-01, that owner confirmed no REA/Hopper sessions or leases and released only the binary-analysis resource.
Original SOLIDWORKS reader agent `01a23134-a141-7d00-973c-1d0a0494edf5` owns that targeted loader investigation.
All application oracles remain with the original native owner.
Fusion binary analysis remains prohibited.
Actual controller leases remain mandatory.

Existing PRs retain their delivery boundaries and evidence.
This claim does not transfer their ownership or qualify an entire feature family.
The parent B02–B07 requirements remain unfinished.
No supported production boundary changes through this claim.
Each implementation records its delivery PR and exact verification revision when available.
The [delivery record](../../Changes/Planning/ReaderWriterSwarmDelivery.md) retains the run and review limits.

### Consolidated implementation checkpoint

The user requested larger coherent commits and fewer PRs.
The active deliveries are [shared PR #437](https://github.com/TryUniCAD/Kit/pull/437),
[SOLIDWORKS PR #440](https://github.com/TryUniCAD/Kit/pull/440) and
[Fusion PR #441](https://github.com/TryUniCAD/Kit/pull/441).
Pushes are authorized.
Queue enrollment, auto-merge and merges are not authorized.
The user's later instruction limits further automated review requests to necessary use.
No reviewer configuration or repository protection changes are authorized by that instruction.

PRs #438 and #439 are closed as superseded.
The coordinator compared every affected Git blob before closure.
All 22 register files and five bundle files were identical in shared revision
`0db73db48d731b26942a97ce2b1beb3c84841e8a`.
Their original branches remain available.

The [independent compatibility record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/Compatibility.json)
binds the exact three source revisions and composed tree.
All 137 selected SDK, CLI, registry and comparison checks passed on native Windows.
The [compatibility refresh](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityRefresh.json) records 152 passing checks on the newer exact composition, including the constrained-solid and profile-publication cases.
The original 137-check record remains unchanged.
Neither local composition is a merged production revision or native conversion acceptance.

The SOLIDWORKS increments are `A04-P03BaseBossBodyCreation` and `A12b-SwDesignOnlyColdReadback`.
They preserve first-body intent and permit exact measured design-only readback.
PR #440 at `71b8b9dbdd30dac893cb2414bff924c3d874e58c` also resolves constrained sketch direction ownership and derives the constrained rectangular solid only when no partition is present.
Present caches remain authoritative.
The [native width and height report](https://github.com/TryUniCAD/Kit/blob/0be0305a60a69158c356b9ba5718206172cfec7d/re/solidworks/measurements/2026/P03WidthHeightLifecycle.json) covers exact candidate SHA-256 `29b581feaf693b2a5e38e2f8bac70d2f3ab2b7f3f4f56be104e64701e0c0a62a`.
Ten normally exited process stages verified independent width and height edits, restoration, save and fresh reopen between healthy controls.
Saved-state SDK verification used pinned revision `c0a401a607759fb0c2589647c2a22af65ebb7ce1`, not current main.
The history-owner archive, complete source semantics and held-out/public writer qualification remain unfinished.

T3 Code Codex `/root` integrates merged Fusion receipt safeguard PR #406 at `6c93bbe4a344302e6ced99d5e89137f6ac09572d` into SOLIDWORKS PR #440 on `fix/pr440-queue-20261201`, from verified head `82ee618bcdb32e9843ea184cd902a5e91e1e21dd`. The later explicit merge request from verified repository administrator `jdharcourt` authorizes queue enrollment and merge under all existing gates. Only generated planning files conflict; source records are retained and outputs regenerated. The nine source hashes in the [compatibility receipt](../../Changes/Research/Readers/Comparison/Ownership/FirstBodyResearchCompatibility.json) remain unchanged. All 54 selected SDK, CLI, saved-part, source-custody, receipt-refusal and archive reconstruction/direction process cases passed across attempts on this composition after restoring missing sparse-checkout research imports from the index. All eight generated-planning coverage and budget-pressure process cases also passed in 52.84 seconds at `9a257a3ab3363d9cdb3223ff34257c865732e4ac`. Hosted checks, review and native queue acceptance remain pending. Original worker ownership and unfinished native qualification remain unchanged; native project synchronization remains unavailable. The later candidate `c35ebf0ff8729b39bed01f18e94d5dea46b4c10b` failed DUO107 on saved-part XML imports. The [XML safety repair](../../Changes/Solidworks/Construction/Metadata/SavedPartXmlSafety.md) uses the hardened parser and declares its existing pinned version as a runtime dependency, retaining all 31 archive members and the complete generated digest. A clean wheel install passes full and design-only readback. All 22 public SDK process cases pass in 11.98 seconds, including eight malicious feature/keyword XML controls and a successful repacked native control. Full production dlint and targeted static checks pass. Fresh CI, review and queue acceptance remain pending; native qualification is unchanged. The subsequent hosted release smoke omitted the declared XML runtime requirement through --no-deps. The [release dependency repair](../../Changes/Packaging/ReleaseWheelDependencies.md) installs declared requirements and checks consistency; the complete script passed at fc3d893d72d6d191904653b151a6bbfa54af5d69 with uv 0.12.5 and CPython 3.11.15, including source archive checks, wheel/sdist builds, an empty-environment install and public entry-point import. Fresh hosted checks, review and queue acceptance remain pending. Candidate dff6a898484f7f8a51fa40d8f1959a1351c81d1d then exposed a separate bare-container dependency gap in codec promotion. The [locked runtime image repair](../../Changes/Ci/Testing/CodecRuntimeDependencies.md) passes both full Docker reader and writer promotion processes at 88c0953ecbf49f1bc8c10ab0021c7aac652f8032: baseline 0/2, repair 2/2, refuted-evidence refusal and exported regression replay each. The unchanged sandbox remains network-disabled, nonroot and read-only; fresh hosted CI, review and native queue acceptance remain pending. The later candidate 683897d6c23ddede7cd0c18571d29a561c768332 reached the complete suite and exposed [candidate compatibility gaps](../../Changes/Ci/Testing/SavedPartCandidateCompatibility.md) in dependency isolation, deferred writer imports, first-body witnesses, report receipts, verification-driver path boundaries and an executable pass in an exception marker. The [degree symbol repair](../../Changes/Solidworks/Archive/DegreeSymbolClassification.md) corrects a real angle-versus-length classification defect behind two unchanged research CLI assertions. All 180 selected SDK, runtime, CLI research and archive cases are verified across the [recorded source-bound runs](../../Changes/Ci/Testing/SavedPartCandidateCompatibility.json). Both unchanged CLI cases pass after the degree fix; the complete boss replay passes in44.92 seconds, and four additive report assertions pass at680be67200a8541cc7731639f49d2da1c2c73ced in7.68 seconds. The broader139 passing archive cases and four initial failures remain recorded. Black, steering, Mypy, Pyright and full production dlint pass. Fresh hosted checks including first-party CodeQL, current-head review and complete native queue acceptance remain pending; no native receipt or acceptance requirement is relaxed. The later candidate bb11c59e9bf5a699e61f0477bf284a33f6c9cbaf exposed an offline registry-cache assumption in both isolated wheel setup cases. The [cold-cache repair](../../Changes/Packaging/WheelColdCacheVerification.md) resolves declared requirements during preparation while retaining isolated runtime network and external-hook blocks. Both real process cases pass with uv0.12.5 and Python3.14.6 in12.73 seconds against exact harness bytes recorded at cb5f4493201fd294f620c077e6753b9fc24dc1dc. Fresh hosted checks, review and native acceptance remain required. The later candidate `2a560a9707523e55abda413e56c1f53bf6e3f762` exposed two stale native-sketch ownership fixture expectations. The [comparison expectation repair](../../Changes/Research/Readers/Comparison/Ownership/NativeSketchComparisonExpectations.md) keeps the comparator and decoder unchanged, requires the identical 57-node graph and all191 unresolved issues with25 native-only records, and independently checks withheld ownership observations. All46 focused process cases pass in16.14 seconds against committed repair `c09d5351d12099ff61a0081769a678a48f2e8664`; fresh hosted CI review and native queue acceptance remain pending.

The Fusion reader adds the measured principal XZ and YZ offset sources.
The [pinned replay](../../../re/Fusion/OffsetFrames20261201/README.md) records 139 strict reads and 2,780 comparisons.
All 109 XY neutral hashes remain unchanged.
The 20 sealed non-XY held-out saves share the source campaign's generator lineage.
The distance-edit prototype retains unchanged typed state from its own source.
That prototype is not a source-free constructor.
The [direct-owned model-only constructor](https://github.com/TryUniCAD/Kit/blob/5cde3c1df2a4cb9ec84dd1699aa7adc31a389c06/re/Fusion/SourceFreeSpanEdit/DirectOwned.md) generates the circular feature and its three saved topology roles from explicit model inputs.
Its six offline cases retain exactly four reciprocal feature-owned literals and no user parameters.
A separate verifier froze three requests before execution and compared actual SDK and CLI JSON without native input opens.
The [symmetric and reverse follow-up](https://github.com/TryUniCAD/Kit/blob/5b42648dc28afb2a869ad81b8cb33e1af22c3525/Documentation/Changes/Research/Encoder/Promotion/FusionSourceFreeSpanModes.md) records nine independently frozen offline cases, including six held-outs.
The evidence retains its exact numerical differences and unmeasured material/appearance contracts.
These are research-only results; native lifecycle/material qualification and public native writing remain unfinished.

Shared children `A06-ProfileMemberOwnership20261201` and `A13-BundleOverwrite`
close proved comparison and publication defects.
The [native run record](../../../re/Fusion/LocalOracle/EncoderRoundTrip/MaterialMatchedBaseline/RunRecord.json)
covers one exact edited cuboid on Fusion `2706.1.17`.
The coordinator verified all four raw-stage hashes and the normalized receipt hash.
The measured candidate passed an independent height edit, restoration and fresh reopen between healthy controls.
Strict CLI publication used revision `3c56f031986e5189fb43570f0ec8026f7e492974`.
This same-format result does not qualify held-out models or a cross-format route.

The next native intake contains 11 candidates and 17 independent driver probes.
Its manifest SHA-256 is `7216c827fa4450ff10b5f266c4304bfb95709e414bd82d08f8f9ec6bd098d243`.
It records expectations only.
Native observations, exact SDK graph agreement and held-out qualification retain separate outcomes.
Original numeric differences and failed or incomplete runs must remain visible.

### Source preservation and native qualification checkpoint

The [expanded verification record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityExpansion.json) retains all 188 selected cases and both sparse-checkout failures before the final isolated case passed.
It also records the independently found signed-zero preparation defect and the later 17-case SDK/CLI repair verification.
The original 137-case and 152-case records remain unchanged.
The [intake verification record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityIntake.json) records 192 initial passes and 13 successful retries after a persistent sparse-fixture correction.
All 205 selected cases were verified across those attempts on unchanged tree `499195b6cf7e64c0aa196eab1b91ded000cdf150`.
This was not one green full run and does not qualify later publication or parser changes.
The [publication admission checkpoint](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityPublication.json) records 36 initial passes and two successful receipt-fixture retries.
All 38 selected cases were verified across those attempts on unchanged tree `fe29c7fe9b4bd92eaa2c5829d51a2fd67efc83c9`.
The native qualification set remained empty; these checks establish refusal behavior, not usable publication.
These checks cover their exact source trees; later changes require applicable fresh checks.

SOLIDWORKS PR #440 now includes raw origin-state inspection, populated configuration ghost inspection, empty keyed property-manager inspection and separately identified save provenance.
The origin word's runtime meaning remains unclassified.
Populated configuration and property writing remain guarded.
Three independently authored collector lanes cover held-out annular inputs, history/visibility variants and origin-state contrasts on the measured build.
Compiling or replaying a collector offline does not qualify its pending native observations.
The prior width/height result remains bound to its exact archive and saved-state SDK revision.

Fusion PR #441 exposes [model-derived span preparation](https://github.com/TryUniCAD/Kit/blob/5db8d7467b364aaefccfe3a3049aa07449b8f978/Documentation/Changes/Fusion/Adapter/FusionNeutralSpanPreparation.md) through the SDK and `kit prepare-fusion`.
It generates one immutable candidate and digest, checks the complete supported input graph, refuses retained unsupported data and preserves occupied destinations.
Preparation explicitly leaves both native acceptance flags false.
The existing ordinary writer guard remains in place.

The [source-free native lifecycle](https://github.com/TryUniCAD/Kit/blob/41a1285f65a99394e9c773ab386df12a39c53954/re/Fusion/LocalOracle/CircularSpanLifecycle/DirectOwnedNativeContrastLifecycle.json) records eight distinct native processes and four strict saved-state reads for one exact generated candidate.
The coordinator independently matched its committed and raw evidence hashes.
Both restored graphs retained changed local material identities and body references.
The [explicit material proof](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/FusionMaterialBijection.json) retains those raw differences and rejects contradictory source fields or references.
That scoped proof does not qualify arbitrary identity remapping or public native publication.

The newer public cyan/red inputs use exact endpoint colors and separately frozen model/control requests.
Their driver, cap and ownership observations remain separate from unproved intrinsic material/appearance equivalence.
Earlier fractional-color and byte/float32 experiments remain visible and unqualified.
The existing cuboid single-edit receipt cannot qualify a two-sided span with two independently driven distances.

Shared JSON-intake and Fusion source-extension audits found real discard/refusal defects.
Their repairs retain complete input records at conversion admission, preserve lightweight inspection behavior and use independent SDK/CLI regressions.
A green selected test run does not close an independently found source-preservation defect.
No B02–B07 requirement, production format boundary or full reader/writer milestone closes through this checkpoint.

### Independent measured progress checkpoint

The [measured record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityMeasured.json) binds a newer 27-case SDK/CLI result and independent native-evidence checks.
All selected cases passed on unchanged tree `d095937b294738be2b803d6cd978e68c5e621753`.
The coordinator reproduced the 44-observation metric report byte for byte.
Six API bounding-box differences remain retained.
The six-lifetime material diagnostic proves the tested active/intrinsic relationship, not a full publication bracket.
The annular control witnesses retain nine receipt/six archive pairs per discovery and held-out case, plus six receipts and two annotation archives.
No Kit-generated annular writer was evaluated.

Two concrete source-preservation findings remain active.
Distinct file handles bypassed the first SDK alias guard.
Annular source reads marked native circles as construction and omitted their profile/radial references.
The exact revisions, report digests and narrower coordinator checks remain in the measured record.

The clean authored neutral material contract contains physical name, SI density and effective body RGBA.
Native intrinsic defaults and asset identities remain separately checked target-construction state.
Native-source material data outside that neutral contract remains guarded.
The blue/green model-generated candidates require fresh matching controls and the complete two-driver lifecycle.
Earlier failed control attempts and inherited-mode experiments remain preserved.
No B02–B07 requirement closes.

The task now has independent D: Git object and linked-worktree metadata storage.
The original repository and worktrees remain preserved.
Static loader analysis remains with the original SOLIDWORKS reader.
All CAD application and runtime-debugger actions remain with the designated native owner.

### Linked-reader and alias-repair verification

The [linked-reader checkpoint](../../Changes/Planning/ReaderWriterLinkedReaderVerification.md)
and [exact evidence record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityLinkedReaders.json)
retain the newer compositions and original failures.
The regular-file alias repair passed 38 selected process cases and refused four
independent path/stream/handle/hard-link aliases before input reads or writes.

A later 140-case selection passed 138 cases and retained two outdated P03 Join
assertions. A newer targeted composition passed all 12 annular, centre, P03/P04
and saved-material SDK/CLI checks. The whole 140-case selection was not rerun
on that later tree. Four pinned annular archives passed 16 full/design/JSON/CLI
reads, retaining circle chains, centre constraints, radius owners and separate
saved Merge intent. Selected feature regions and saved-body partition ownership
remain active work.

The coordinator verified eight blue native receipt sets, six archives and eight
ordered native lifetimes. Offline replay passed 22 geometry observations, 16
candidate-material observations and four saved-material comparisons. The two
remaining saved groups are legacy appearance and body texture mapping. Restored
graphs retain two linked material identity differences. No publication receipt
was issued. Independent green and new mapping-rule held-out evidence remains
separate and pending in this checkpoint.

The first subprocess failures selected an older editable checkout after a
directory change. The new [CLI source-identity gotcha](../../Gotchas/Ci/Testing/CliSubprocessCanSelectAnotherCheckout.md)
records the measured cause and absolute-path correction. Those failures remain
retained and do not establish an intended-source regression.

## Deterministic encoder work

The user assigned the first two-format encoder milestone to Codex on 2026-11-25.
The delivery is [PR #297](https://github.com/TryUniCAD/Kit/pull/297), branch `codex/deterministic-encoder-roundtrip`.
Three worker chats own the shared pipeline, SOLIDWORKS adapter, and Fusion adapter respectively.
Each worker uses three subagents. Routine encoder jobs keep model advice disabled.
PR #158 is closed. Its retained programme requirements and evidence remain the basis for these child steps.

| ID   | Scope                                                         | Owner                   | Depends on                                    | Status   | Exit condition                                                                                                                                |
| ---- | ------------------------------------------------------------- | ----------------------- | --------------------------------------------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------- |
| A11c | Qualified cuboid JSON reconstruction and extrusion-depth edit | Codex Fusion worker     | A05, A06, qualified public Fusion writer, A14 | checking | Generated candidates pass deterministic process checks and independent native open, edit, rebuild, save, and reopen measurements.             |
| A12a | Bounded line-loop boss JSON reconstruction and depth edit     | Codex SOLIDWORKS worker | A04, A06, measured part writer, A14           | checking | Held-out candidates pass native measurements and the public SDK publishes bytes bound to a valid exact-build receipt.                         |
| A13a | Shared encoder jobs and receipt handling                      | Codex shared worker     | A03, A11c, A12a, A14                          | checking | The existing research CLI generates both formats, preserves evidence through retries, and distinguishes generation from native qualification. |

The SOLIDWORKS starting scope is a qualified cold part or supported authored graph.
Ordinary vendor partition layouts still need reader semantics before they can enter this path.
The [measured SOLIDWORKS build extension](../../Changes/Solidworks/Construction/SolidworksEncoderOracleBuild.md) qualifies exact build `34.4.1.1011` alongside `34.5.2.0604`.
Four candidates passed twenty owned process lifetimes and 616 numeric comparisons on the observed SP04.1 executable.
Eight SDK publications reproduced those measured archives through the registry and direct writer.
Fusion measurements target the observed installed build `2706.1.17`.
Native execution, output acceptance, public publication, PR checks, and merge-queue acceptance each retain their own evidence.

### A13a-FusionPreparedInputs: per-role Fusion writer input replay

The Codex shared encoder worker owns this checking task on `codex/fusion-prepared-encoder-inputs`.
Delivery is [PR #305](https://github.com/TryUniCAD/Kit/pull/305), based on the [encoder round-trip branch in PR #297](https://github.com/TryUniCAD/Kit/pull/297).
The task depends on A11c's constrained constructor and A13a's schema 2 artifact and receipt checks.
The exit requires source-free process replay of exact measured candidate bytes and continued acceptance of earlier schema 1 evidence.
Unsupported and changed source states must still be refused. A05c saved-source generation remains separate.

The Fusion worker owns the vendor-resaved constrained cuboid reader in [PR #299](https://github.com/TryUniCAD/Kit/pull/299).
[PR #303](https://github.com/TryUniCAD/Kit/pull/303) records the same-source writer research and native measurements. Independent archive-free generation and complete acceptance remain open.
The SOLIDWORKS worker owns vendor-authored blind boss work under A12b. [PR #300](https://github.com/TryUniCAD/Kit/pull/300) records reader and custody evidence.
[PR #304](https://github.com/TryUniCAD/Kit/pull/304) records the single Top annotation research generator and fresh native observations for its exact output.
Broader source-family admission and measured public writer acceptance remain open.

## Programme status

A01 is complete as a source-backed contract and capability audit.
**Current work: A02d capture evidence, A04c/A05 semantic qualification, A06 comparison implementation, A08c/A08e workers and A14b regression evidence.**
A05a reader integration and A08a supervisor process gates passed at `c1c3fcce5b8b67373113ec44ad5d122a52bd7260`.
A05 includes fresh licensed observations for the four circular controls and the scoped packaged reader. Editable target acceptance remains open.
The original deterministic work was coordinated in dependency order on [PR #94](https://github.com/TryUniCAD/Kit/pull/94).
A04a–A04b and A03e are verified at code checkpoint `eba0ab488a6a00e2a31fd5ed8ab0bee564b371db`.
The work is published on the shared PR head.
A02's corpus tooling and paired specifications are complete; independent capture qualification remains blocked.
Claim subsequent runnable child steps explicitly.
Model execution and policy exceptions retain the approvals described in the plan.
Read the [A01 decision and evidence](NeutralContractAudit.md) before claiming subsequent authorized work.

Keep identifiers stable when splitting work or revising estimates.
Use suffixes for new child steps and retain the parent identifier.
Each contributor claims a step through a PR comment before starting authorized work.
Record the owner, task branch, dependencies and current revision.
Check existing claims before claiming overlapping work.
Coordinate shared files explicitly and preserve other contributors' changes.

The document is the durable register.
It is the only maintained record of step status.
Other pages link here instead of repeating status.
PR comments provide the event history and evidence links.
Update the owner and status cells when an accepted documentation change records a new claim or disposition.
The controller's SQLite ledger is a separate runtime artifact.

Statuses are `planned`, `active`, `blocked`, `checking` and `complete`.
Use `complete` only after the row's exit criterion has matching evidence.
A local patch, model answer or posted review request does not establish completion.
If work pauses or changes owner, post a handoff with remaining tasks.

## Step register

### SOLIDWORKS partition reader follow-up

#### B04-SW2026-PARTITION-VERTEX-BOUNDARIES

The SOLIDWORKS reader lane owns this active child on
`codex/sw-active-partition-vertex-read`. [PR #340](https://github.com/TryUniCAD/Kit/pull/340) delivers this child.
The branch starts from [PR #121](https://github.com/TryUniCAD/Kit/pull/121) at
`c0a401a607759fb0c2589647c2a22af65ebb7ce1`. It depends on that revision's
complete typed partition reader, the accepted
[terminal-fin geometry rule](https://github.com/TryUniCAD/Kit/pull/171) and
the [record-boundary evidence](https://github.com/TryUniCAD/Kit/pull/334).
The original B04 and B08 owners and delivery boundaries remain in place.

The child covers read-only geometry projection for one current-schema active
partition when legacy projection returns no model. Complete typed record
boundaries and fin, vertex and point ownership must explain every replacement
in the full vertex-use table. The repair preserves successful legacy output,
terminal-fin orientation, raw payloads and existing unsupported-profile behavior.

Exit requires the published SDK process to preserve complete geometry on the
four-line and locked vendor controls, reconstruct the five-line case with
its signed outward rings, retain older and unsupported profile behavior, and
pass an independently authored case sealed before implementation. Native
acceptance and complete source preservation have separate exit criteria.

#### B04-SW2026-P03-ATTRIBUTED-ACTIVE-BREP

The SOLIDWORKS reader lane owns this active production child on
`codex/sw-p03-attributed-active-brep`. The
[ownership claim](https://github.com/TryUniCAD/Kit/pull/340#issuecomment-7184890467)
is recorded. Delivery goes through [PR #348](https://github.com/TryUniCAD/Kit/pull/348).
It starts from [PR #340](https://github.com/TryUniCAD/Kit/pull/340)
at `a5ffad5483db0f99a6162e1934786da41cbc2063`. It uses the
[trim research](https://github.com/TryUniCAD/Kit/pull/343), the
[complete owner evidence](https://github.com/TryUniCAD/Kit/blob/3e679f036f48cce3b56950bad5a6cb6df637270d/re/solidworks/records/SavedActiveOwnerBoundary.md)
and the [prior native measurements](https://github.com/TryUniCAD/Kit/pull/338).
The child does not merge either research branch or change the reader
ownership of [PR #121](https://github.com/TryUniCAD/Kit/pull/121),
[PR #254](https://github.com/TryUniCAD/Kit/pull/254) or
[PR #255](https://github.com/TryUniCAD/Kit/pull/255).

After the normal and fin-shadow decoders both return no model, the new
path may qualify a current active partition with one supported planar
solid. It requires the complete typed active graph, reciprocal saved
owners, finite vertex incidence, valid oriented boundaries and proved
carrier links. It keeps all saved attributes and full original payloads
and binds the source face annotations that the existing projection
supports. The unchanged generic scanner, imported local and pocket
readers, rollback records, raw extraction, and model-only behavior stay
outside this child.

Exit requires fresh installed SDK and CLI process evidence that the
exact saved derivative restores its B-rep with all eight vertices and
native-measured geometry, because its typed attributed rows are retained.
The existing six-case matrix must stay correct. Unsupported or
inconsistent graph, carrier and annotation cases must still refuse.
The test records the exported payload hashes and exact admitted source.
The merge queue, production writer and whole-source conversion remain
separate. No new CAD run is required for this decoder evidence.

The [reader evidence](../../Changes/Solidworks/Archive/Partition/SolidworksAttributedActivePartition.md)
records the disclosed source's verified strict SDK and CLI geometry,
matching raw and model-only output, and a passing planned component
regression. Independent native-saved generalization remains open.

#### B04-SW2026-P03-TRIMMED-CARRIER-BOUNDARY

The SOLIDWORKS reader lane owns this active research child on
`codex/sw-p03-trimmed-carrier-boundary`. The
[ownership claim](https://github.com/TryUniCAD/Kit/pull/340#issuecomment-7183988012)
is recorded. [PR #343](https://github.com/TryUniCAD/Kit/pull/343) delivers this child.
It starts from [PR #340](https://github.com/TryUniCAD/Kit/pull/340)
at `a5ffad5483db0f99a6162e1934786da41cbc2063` and uses
[PR #121](https://github.com/TryUniCAD/Kit/pull/121) at
`c0a401a607759fb0c2589647c2a22af65ebb7ce1` for the pinned comparison reader.
The [P03 native lifecycle](https://github.com/TryUniCAD/Kit/pull/338)
supplies the exact saved 12 mm control. [PR #255](https://github.com/TryUniCAD/Kit/pull/255)
retains its indexed rollback scope and shared reader extension points.

The active-cache source SHA-256 is
`dcea552fa4751563c124fb1dc571f3e0b36c0ce37ce39610b45f7717d8687115`.
In the repaired reader, typed traversal reached an unmapped kind 133 before
vertex table validation. The generic geometry path independently reported
a missing vertex use. The scope is read-only research on the active cache,
its typed record boundaries and the relationship between those observations.

Exit requires the exact loader class and effective saved-field layout,
independently checked record extents, carrier and basis ownership, parameter
domain and directed endpoint evidence, and a complete current traversal or
the specific next unsupported record. The evidence must distinguish a
consumed carrier from ancillary retained data, and compare the earlier
missing vertex use against the physically decoded graph. The existing
research pipeline records any unsupported owners and controls. A production
reader change and native qualification have separate delivery and exit
criteria.

The [saved trim research](../../../re/solidworks/records/SavedTrimmedCarrierBoundary.md)
confirmed the kind 133 descriptor and first 86-byte record, its line
basis, and its endpoint agreement with the retained native measurement.
The typed walk stops at kind 141 after 84 records. Full carrier ownership
and the three missing vertex uses in the general reader remain open.

#### B04-SW2026-P03-ACTIVE-OWNER-BOUNDARY

The SOLIDWORKS reader lane owns this active research child on
`codex/sw-p03-active-owner-boundary`. The
[ownership claim](https://github.com/TryUniCAD/Kit/pull/340#issuecomment-7184604274)
is recorded. [PR #345](https://github.com/TryUniCAD/Kit/pull/345) delivers this child.
It starts from [PR #343](https://github.com/TryUniCAD/Kit/pull/343) at
`0170e1a96b6972f48a5b2d0050b59eff792f25dd`. The two loader and wire
evidence commands preserve the original trim findings.
It retains the production
and rollback ownership of [PR #340](https://github.com/TryUniCAD/Kit/pull/340),
[PR #121](https://github.com/TryUniCAD/Kit/pull/121) and
[PR #255](https://github.com/TryUniCAD/Kit/pull/255). The measured native save
and controls remain bound to [PR #338](https://github.com/TryUniCAD/Kit/pull/338).

The exact saved derivative active payload is
`af3dd2ac0b09608ef1d48207b0cce8d0a395fdc4adabd97a53522e12c4c9cf56`.
The typed research walk stops after 84 records at physical kind 141.
This child qualifies its loader descriptor and pointer transfer, saved
record extents and actual ownership. The offline walk must use the proved
format layout, preserve record identities and stop at any further unknown.

Exit requires the complete typed active graph or the exact subsequent
boundary, and a comparison between the verified vertex records and the
general reader's missing attributes 69, 73 and 78. Every newly claimed
edge, point or carrier correspondence needs its actual reference and
independent endpoints. If the remaining bytes prevent a join, record
where the proof stops. The research does not change the production SDK
or require a new native acquisition.

The [active graph evidence](../../../re/solidworks/records/SavedActiveOwnerBoundary.md)
reaches the exact terminator, resolves all declared pointers and retains
the three saved attributed vertices. An independent native comparison
matches all edge endpoints and outward face loops. The offline typed
builder reproduces one closed solid. Public geometry recovery and source
annotation binding remain separate.

### PR 158 implementation follow-up

#### A08b-CatalogueThroughput: catalogue rescan groups and A03 overhead

Codex owns this checking task on [PR #282](https://github.com/TryUniCAD/Kit/pull/282) from `14570404846c8aa1f90b02e68d6f70a419719ca7`.
Dependencies are A03 owner and lease fencing, A08b grouped sessions and the pinned offline calibration.
The scope covers the fresh catalogue rescan cap, grouped staging renewal and grouped settlement lease checks.
Exit requires matched calibration, equal per-archive output hashes, and coverage of grouped receipts, restart recovery and singleton retries.
The Windows sweep and candidate replay accepted the same 64 archives once per arm with equal neutral hashes.
The candidate cap-eight arm removed eight heartbeat calls, with higher total wall time in the replay.
The short physical probe reached six simultaneous readers and did not sustain the requested overlaps.
The matched P03 catalogue replay changed two groups of four into one group of eight and retained equal neutral outputs and job results.
See [catalogue rescan throughput](../../Changes/Research/Supervisor/Catalogue/CatalogueRescanThroughput.md) for revisions, timings and limits.

#### A04-PlanePlacement: timestamp-independent principal references

Codex owns this reader repair on `codex/solidworks-plane-placement`, based on main `9e2049c73028b8f4d00d142a35a3fb42f1c23b92`.
Delivery is [PR #270](https://github.com/TryUniCAD/Kit/pull/270), authorized for publication on 2026-11-23.
Dependencies are the native ladder inputs and measured source observations from merged PRs #263 and #267.
The [change entry](../../Changes/Solidworks/Inspection/Parts/SolidworksPlanePlacement.md) records the original offline evidence for 144 files, 288 public-reader comparisons, 24 timestamp variants, ten principal-pose refusals, and nine explicitly unqualified fallbacks.
All captured centroids agree; the 58 older pinned part documents retain identical serialized output.
Review found that accepted in-plane rotation was lost at the neutral datum reference. The owned-sketch reader now explicitly refuses that unsupported rotation.
Origin owner lookup retains its existing unavailable-owner fallback. A scoped process witness checks this boundary without changing a captured archive.
The circular and rectangle attachment corruption cases now require the documented format error in both public read modes.
Status is checking. Fresh revision-bound CI, review, source-audit and merge-group evidence must cover these follow-ups before completion.
The exit covers source placement and its shared-suite process regressions.
Fresh native acceptance, complete typed rectangle admission, and conversion qualification remain outside this result.

#### A08b-SharedQueue: shared research requests and advice budgets

Codex owns this checking task on `codex/shared-research-queue`; delivery is [PR #272](https://github.com/TryUniCAD/Kit/pull/272).
Dependencies are the A03 controller, A07 scheduling, A08 supervisor pools and the existing optional advisor integration.
The scope is local shared request deduplication, subscriber-aware supersession, bounded priority queues and shared advisor admission.
Independent instances explicitly select the same local controller store and advisor state; one supervisor owns the controller store.
The exit requires real process-boundary concurrency, cancellation, recovery and provider-budget evidence, plus current-head PR checks and configured review.
Six real-process queue scenarios and five disposable-provider advice groups passed locally with Python 3.14.7. The source and verification details are in the [change entry](../../Changes/Research/Supervisor/Coordination/SharedResearchScheduling.md).
No CAD capability, native acceptance flag or production conversion route changes.

#### A05-RectangleRecovery: bounded reader qualification

Codex owns this active follow-up on `fix/native-rectangle-qualification-20261122`, based on main `7a0a987ec2f1ab4099c839621a8e51d18bcfa872`.
Delivery PR is [#265](https://github.com/TryUniCAD/Kit/pull/265); current-head CI and configured review are pending. Queue candidate `06b002441448d2e961629215cdc09768ea8b1530` was rejected for the combined policy/native deadline after its subprocess tests passed. The [scheduling repair](../../Changes/Ci/NativeCompatibilityScheduling.md) shards the complete roster with the user-authorized twelve-minute buffer; fresh queue acceptance remains required. Dependencies are merged PR #263, the strict reader, and licensed native workers.
Scope is unconstrained millimeter XY reverse and positive YZ rectangle evidence, plus native worker recovery investigation.
Fresh constrained controls and separately authored unconstrained controls distinguish authoring deficiencies from unsupported reader grammar.
The exit requires strict CLI replay, native numerical comparisons, retained negative cases, shared-suite integration, and current-head CI and review.
This child does not close conversion acceptance, XZ or reverse-YZ support, or the full native catalogue.

#### A08h-LadderRecovery: recovered native corpus

Codex published this evidence on `feat/solidworks-ladder-recovery-20261122`, based on fresh main `5b9f330282e5c3a3a41b3f04bf9ab7f02d2da538`.
Delivery PR [#267](https://github.com/TryUniCAD/Kit/pull/267) merged as `b9b9430ac3ce09afb171183cfc778878be90bfdb`. Dependencies are merged PR #263, the existing research controller and licensed source captures.
The [package](../../../re/solidworks/FeatureLadderRecovery/README.md) retains 37 complete native cases and 111 strict decodes, plus two failed-batch salvage files.
Original controller failures remain recorded. The archived reports retain fifteen matching front-plane centroids and 96 wrong top/right placements.
The exit requires verified artifact hashes, sanitized provenance, explicit semantic failures and current-head publication checks and review.
The separately verified A04-PlanePlacement repair above preserves those historical reports; this evidence does not close conversion acceptance.

#### A08h-Ladders2026: native campaign evidence

Codex owns this scoped research-evidence follow-up on `feat/deterministic-campaign-20261122`.
Delivery PR: [#263](https://github.com/TryUniCAD/Kit/pull/263). Dependencies are merged PR #158, merged PR #207, and licensed native API workers.
The [package](../../../re/FeatureLadders2026/README.md) records 96 planned batches at `c8d85d713dc357770115329e9f1bcb027dbfca4f`.
Fifty-nine batches produced 177 files; 57 strictly projected to neutral documents and 120 retained explicit neutral refusals.
All 120 refused Fusion files parsed at the typed native-state layer. Thirty-seven SOLIDWORKS cases failed or remained dispatch-blocked.
Status: checking for publication; native recovery and semantic qualification remain blocked.
The packaging exit requires verified corpus hashes, sanitized evidence, documented failures, and current-head PR readiness.
This child does not close A07, A08c, A13, A15, B02, B03 or any supported production boundary.
Production reader repairs require a separately scoped follow-up with independently corroborated rules and held-out evidence.

A08h is checking on [PR #207](https://github.com/TryUniCAD/Kit/pull/207), branch
`codex/catalogue-native-authoring`, owned by Codex. It
connects catalogue selection to the existing native builders with parameter
overrides and automatic downstream decoding. One complete configured P03 run
created eight native archives, verified them in fresh processes, and automatically
completed the dependent deterministic decoder job. Its 53 findings per sample
remain explicit. Dependencies are A03/A08 worker
ownership, the P01–P05 builders, and the catalogue/resume implementation. Its
remaining native and process acceptance is recorded in
[catalogue sample authoring](../../Changes/Research/Supervisor/Catalogue/CatalogueSampleAuthoring.md).
This child does not close A07 inference, A13 conversion acceptance, or A15 pilot
requirements.

#### A08h-OwnedExit: catalogue capture shutdown

Codex owns the shutdown repair on `codex/solidworks-capture-shutdown`.
Delivery is [PR #289](https://github.com/TryUniCAD/Kit/pull/289).
It depends on PR #207's configured native worker,
the licensed SOLIDWORKS host and its exclusive application lease. [PR #288](https://github.com/TryUniCAD/Kit/pull/288)
owns the separate paired-case batching work. Exit requires normal owned process
exit, independent reopen and recorded decoder results for the failed P04 cases,
plus batch and control coverage and the applicable CI and review gates.
All six previously failed cut-extrude cases passed capture, reopen and
decoder execution across the exact and paired replays. The written-recipe
replay completed both native process exits and reached a separate thin-wall
geometry check. PR #291 recovered all three written recipes. The standalone
driving-dimension case passed after a retry. The combined probe verified
both phases on the first attempt after adding the empty-session exit request.
The final combined batch worker reproduced two shutdown timeouts and
recovered on the third fresh attempt with six reopened archives and a
completed decoder job. The applicable PR and queue gates remain separate.
[Change entry](../../Changes/Research/Supervisor/Catalogue/SolidWorksCaptureShutdown.md)

#### A08h-CaseIsolation

Codex owns the consolidated SOLIDWORKS repair and case isolation on
`codex/solidworks-capture-resilience`. It depends on the catalogue worker
and artifact intake from PR #207. Delivery combines the changes from PRs
#289 and #291. Exit requires proven shutdown recovery, held-out thin-wall
measurements, and a process check showing that a refused case cannot block
or supply evidence to a healthy sibling decoder.
[Delivery PR #292](https://github.com/TryUniCAD/Kit/pull/292)
[Change entry](../../Changes/Research/Supervisor/Catalogue/SolidWorksBatchRejectionIsolation.md)

A08i uses branch `codex/reusable-feature-builders`. The user authorized source-only
publication with A08j/A08k on [PR #207](https://github.com/TryUniCAD/Kit/pull/207)
on 2026-11-21. The bounded offset-start run at `7a868f5e` passed native creation,
edits, restoration and fresh reopen, then automatically completed its decoder job
with unresolved findings. One of the nine new bindings is native verified; full
decoder qualification remains incomplete. The focused process checks passed 103 cases.
See [reusable recipe builders](../../Changes/Research/Supervisor/Catalogue/ReusableRecipeBuilders.md)
for the nine bindings, parameter grid, retained attempts, and execution limits.

Task `A08h-PairedBatch`, owned by Codex on `codex/solidworks-capture-batching`, is checking.
It extends the existing three-case native batches to P01–P05, preserving independent reopen verification and per-case decoder artifacts.
Dependencies are A08h/A08i, owned native lifetimes, and controller artifact admission.
Native verification passed on source `231ffae38c7a9ca83705c6705e7d382d05c1e208`. Delivery is [PR #288](https://github.com/TryUniCAD/Kit/pull/288), merged as `ba0c2ef00e59043f91a51171409c0e91ecf2f8cf` on 2026-11-26.
The measured P01/P03/P04 batch reused two application processes for 25 saved files and automatically completed three overlapping decoder jobs.
Both native processes exited normally. Decoder semantic findings remain explicit.
The merged delivery head passed current-revision CI with maintainer approval by jdharcourt. Configured bot review is absent, so the exit below remains open.
Exit requires measured native batching, automatic decoder receipts, and current-revision CI and configured review.
Saved plans retain their original submissions. Full decoding and conversion qualification remain separate requirements.
See [paired-case batching](../../Changes/Research/Supervisor/Catalogue/PairedCaseBatching.md).

#### A08i-ThinWall

Codex owns the correction on `codex/solidworks-thin-wall-side`. The
correction depends on the written-recipe worker from PR #207 and the
licensed SOLIDWORKS measurement host. Its exit requires matching wall side
with XY, YZ and XZ controls, edits, independent reopen and downstream
decoder receipts plus the applicable publication gates. The combined native
replay passed all three written recipes and ran the three dependent decoders.
[Thin-wall change entry](../../Changes/Research/Supervisor/Catalogue/SolidWorksThinWallSide.md)
[Delivery PR #291](https://github.com/TryUniCAD/Kit/pull/291)

A08j, owned by Codex on the same local branch, is checking the
[written recipe campaign](../../Changes/Research/Supervisor/Catalogue/WrittenRecipeCampaign.md).
It depends on A08h/A08i and drives every written recipe through the existing
runner with a persistent assistant handoff for missing mappings and failures.
Its workflow checks cover the complete selected written roster, restart and
rejection of unsupported assistant completion claims. Native recipe coverage and
full decoder qualification remain separate exit criteria.

A08k's bounded first delivery is complete on local branch `codex/automatic-builder-development`, owned by
Codex, with dependencies A08h/A08i/A08j and the existing provider/native ownership
contracts. The [automatic builder-development loop](../../Changes/Research/Supervisor/Catalogue/AutomaticBuilderDevelopment.md)
implements opt-in generation, bounded repair, independently reserved qualification,
immutable runtime registration and dependent capture/decoding for the scoped positive
XY offset plane. At frozen source `d61c3be4`, an actual two-call loop repaired an
injected distance defect, rejected a wrong-support plane, passed three reserved
cases, registered its source and accepted a separate sample. The dependent decoder
ran deterministically with 55 unresolved findings per archive; conversion remains
unqualified. Eighteen new and two unchanged campaign process checks pass. This work
does not close decoder, conversion or Fusion qualification. On 2026-11-21 the user
authorized publishing the source changes to [PR #207](https://github.com/TryUniCAD/Kit/pull/207),
head `codex/catalogue-native-authoring`. The isolated implementation branch and all
private native evidence are preserved. Vendor binaries and native capture archives
remain excluded from publication.

The user assigned SOLIDWORKS and CAD-independent implementation to Codex on 2026-11-17.
Delivery remains on [PR #158](https://github.com/TryUniCAD/Kit/pull/158), from isolated branch `codex/pr158-solidworks-completion`.
The starting source revision is `a6cc279f629d088c526a654149bb9dc99a8b2bb6`.

| Child ID | Owner | Scope                                                                                   | Depends on                                             | Status   | Exit condition                                                                                                                                                            |
| -------- | ----- | --------------------------------------------------------------------------------------- | ------------------------------------------------------ | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A07d     | Codex | Bind every inference execution to its normalized job, inputs and dependency fingerprint | A03 session contract and existing A07 process coverage | complete | Actual runner processes reject changed session identities and malformed evidence while valid controller sessions retain their existing outcomes                           |
| A08f     | Codex | Queue the existing P02 circular SOLIDWORKS readback and pin ownership helpers           | Existing P02 collector, A03 and A08e                   | complete | Queue, timeout recovery and source-integrity process checks pass. The licensed queue accepted all five P02 observations with healthy controls                             |
| A08g     | Codex | Fence supervised Windows worker entry after durable session publication                 | A03 ownership and leases, A08a                         | complete | Real worker processes enter only after metadata publication and current-owner lease validation, including grouped claims and startup failure cleanup                      |
| A08i     | Codex | Reusable builders for nine named SOLIDWORKS catalogue recipes                           | PR #207 catalogue authoring and A03/A08 ownership      | checking | Source-pinned native creation, edits, fresh reopen, healthy controls, and dependent decoder receipts demonstrate each claimed binding without hiding unresolved semantics |

Commit [`c572f1ac`](https://github.com/TryUniCAD/Kit/commit/c572f1ac8dfa613e8ff6bf9ea99e2be375deb63c) passed 63 combined inference, Windows launch, readback, and rearm process checks.
The [inference session change](../../Changes/Research/Controller/InferenceSessionIntegrity.md) also records a passing historical archive gate.
The [Windows launch change](../../Changes/Research/Supervisor/WindowsLaunchAuthorization.md) records the 18-case Windows regression.
The [native progress record](../../Changes/Research/Workers/SolidWorks/NativeReadbackProgress.md) identifies the pending SOLIDWORKS control close.
The [session lifetime change](../../Changes/Research/Workers/SolidWorks/OwnedReadbackLifetime.md) records the trace, recovery and subsequent owned-session checks.
At [`ee53cf7`](https://github.com/TryUniCAD/Kit/commit/ee53cf759f08a1f5608311fea0447e97a4a681fa), SOLIDWORKS accepted five P02 and 14 P01/P03 readbacks.
Both healthy controls matched in each run, each owned process exited normally, and both acceptance fences cleared.
P04 timed out in the final control close after all 11 capture calls and retained zero accepted observations.
The [original-order P04 rerun](../../Changes/Research/Workers/SolidWorks/FinalControlVisibility.md#original-order-queued-confirmation) then accepted all 11 captures and both controls at `9fc3c9a2`, with normal owned exit and acknowledgement.

The A04d [standalone circle reader](../../Changes/Research/Readers/SolidWorks/StandaloneCircleSketch.md) matched five pinned P02 controls through the public SDK.
The change preserves the driving diameter, Origin coincidence and principal support while reporting zero bodies for the proved sketch-only history.
A12 now has an optional [constructive VisualStates member](../../Changes/Research/Writers/SolidWorks/Metadata/SolidWorksConstructiveVisualState.md) for research packages.
Eight saved members reconstructed exactly, and a separately authored state passed offline package checks.
The integrated reader and writer research passed 80 focused checks.
The [native Student-context Boss witness](../../Changes/Research/Writers/SolidWorks/Metadata/NativeStudentBossWitness.md) confirms one independently generated rectangular Boss opened, accepted three live dimension edits and restorations, saved, and rebuilt in a fresh process.
The saved display-state name and feature visibility persisted. The default appearance reset to gray, and qualified public writer acceptance remains open.
The [explicit appearance work](../../Changes/Research/Writers/SolidWorks/Metadata/SolidWorksConstructiveVisualState.md#explicit-document-appearance) adds source-free document RGB and strict readback of the observed native saved locator across all three appearance owners. Both saved colors persisted through fresh read-only reopen and normal owned exit. The earlier writable-session exit failures remain recorded.

The registered SOLIDWORKS application points to build `34.4.1.1011`, matching the retained native readback.
A separate older installation reports build `33.0.0.5050`.
Native execution must use the registered matching installation and preserve unrelated sessions.
Independent source admission, qualified graph pairs, complete native writing, bidirectional acceptance and the two-week pilot retain their existing exit conditions.

| ID                       | Deliverable                                                                                    | Depends on                                                                                                                                                                                                   | Owner                 | Status   | Exit criterion                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| ------------------------ | ---------------------------------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ | --------------------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A01                      | Neutral contract and capability audit                                                          | None                                                                                                                                                                                                         | jdharcourt            | complete | Existing fields, demonstrated gaps, version scope and independent acceptance requirements documented                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| A02                      | Pinned corpus and paired authoring specifications                                              | A01                                                                                                                                                                                                          | jdharcourt            | blocked  | Hashed inputs, actual measurements, missing dependencies and independent holdout families recorded                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| A03                      | Durable evidence store and job controller                                                      | A01                                                                                                                                                                                                          | jdharcourt            | complete | Transactional jobs, dependency invalidation, leases, bounded retries and interruption recovery verified remotely                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| A04                      | SOLIDWORKS → neutral reader integration                                                        | A01, A02a                                                                                                                                                                                                    | jdharcourt            | active   | Initial sketches and feature variants preserve required semantics and report unresolved records accurately                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| A05                      | Fusion → neutral reader integration                                                            | A01, A02a                                                                                                                                                                                                    | Stephen316            | active   | Equivalent initial designs serialize through the same contract with independently supported meaning                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| A06                      | Semantic graph comparison                                                                      | A02c, A04, A05                                                                                                                                                                                               | jdharcourt            | active   | Equal, intentionally different and ambiguous paired cases report correctly without broad identity masking                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| A07                      | Bounded deterministic inference and priority scheduler                                         | A03, A06                                                                                                                                                                                                     | Codex A07             | blocked  | Real shared gaps yield traceable hypotheses, counterexamples and affected-file rescans without models                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| A08                      | Controlled sample and trace workers                                                            | A02b, A03                                                                                                                                                                                                    | jdharcourt            | active   | Exact recipes and versioned receipts work with healthy controls; absent workers block only dependent jobs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| A09                      | Scoped field maps and typed codec candidates                                                   | A07                                                                                                                                                                                                          | Unassigned            | blocked  | Solved pad-then-pad family is reproduced without model calls, with independent proof and zero donor blocks                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| A10                      | Optional model investigation packets                                                           | A08a, A07, A09                                                                                                                                                                                               | Unassigned            | planned  | Models-off operation, fixed two-step escalation, a failure log, repeat-failure start-step routing, validated responses, cost limits and false-proposal rejection verified                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                            |
| A11                      | Portable neutral → Fusion writer                                                               | A01, A06, A09                                                                                                                                                                                                | jdharcourt            | blocked  | Qualified portable graphs generate native files without source replay, proprietary runtime or opaque replacements                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                    |
| A12                      | Portable neutral → SOLIDWORKS writer                                                           | A01, A06, A09                                                                                                                                                                                                | Codex                 | blocked  | Qualified portable graphs generate native files from understood fields and reject unsupported required semantics                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| A13                      | Bidirectional native acceptance                                                                | A04, A05, A08, A11, A12                                                                                                                                                                                      | Unassigned            | planned  | Both routes match body count, volume, center of mass and feature history, preserve all required constraints/dependencies, and pass independent driving-parameter edits, restoration, rebuild and save/reopen with healthy controls                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| A13-P03AdmissionMatrix   | Evidence for the first public writer admission prerequisites on the exact archived P03 pair    | A04c, A05c, A06d, A11b, A12b and prior A13 route preflight                                                                                                                                                   | Shared encoder worker | checking | [PR #335](https://github.com/TryUniCAD/Kit/pull/335) from `codex/p03-public-admission-matrix`. Repeat the two installed public routes on exact source pins. Record the first refusal, full SOLIDWORKS native and unresolved reader inventory, typed Fusion material ownership, and source-measured evidence with distinct owner responsibilities. The [pinned admission matrix](../../Changes/Research/Readers/Comparison/PinnedPublicAdmission.md) records both current refusals, every native definition and the measured changes with the paired handoff. No widened writer admission or native acceptance.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |
| A13-P03FusionBossRequest | Persist and replay the P03 sketch and Boss request through the existing Fusion research writer | A13-P03AdmissionMatrix, A06d-P03DirectionOwner, A11b, [PR #121](https://github.com/TryUniCAD/Kit/pull/121) reader `c0a401a607` and [PR #325](https://github.com/TryUniCAD/Kit/pull/325) request `e0bd3718c6` | Shared encoder worker | checking | Branch `codex/p03-fusion-boss-request` from [PR #335](https://github.com/TryUniCAD/Kit/pull/335) `3990a5e369`. The [delivery PR #339](https://github.com/TryUniCAD/Kit/pull/339) is open. The [claim](https://github.com/TryUniCAD/Kit/pull/335#issuecomment-7183095207) records the agreed Fusion research file ownership. Reuse the [Origin-aware source Boss probe](../../Changes/Research/Readers/Comparison/FusionSourceBossProbe.md) and its independent source capture. Bind the exact source Origin owner and span, Front support, corner aliases and seven ordered saved relations. Verify distinct target argument and observer roles through strict readback. Two fresh source-absent processes must produce identical candidates. A changed source, owner, span, operand order or missing Origin must refuse before output. Record the reversed height operands and the Join and Create difference. The [verified replay](../../Changes/Research/Readers/Comparison/FusionBossRequestReplay.md) reproduces the candidate and returns a read-only document in the unchanged public reader. Full source and native acceptance remain open. |
| A13-P03FusionNativePlan  | Prepare a sealed licensed verification plan for the exact generated P03 Fusion Boss            | A13-P03FusionBossRequest, [PR #339](https://github.com/TryUniCAD/Kit/pull/339) `97620392e7`, existing P03 Fusion witness, source reopen and healthy Fusion control                                           | Shared encoder worker | checking | Branch `codex/p03-fusion-native-plan`. The [delivery PR #342](https://github.com/TryUniCAD/Kit/pull/342) is open. The [claim](https://github.com/TryUniCAD/Kit/pull/339#issuecomment-7183845750) records the agreed scope. Reuse the existing witness and plan preparation. Bind the input archive, replay report, original request, source witness, checked helper bytes, SDK fingerprints and loaded control to exact digests. Repeat full strict public and typed owner readback. Seal the same two-phase launch contract without executing it. Non-macOS plans remain offline only. The existing native entry checks the sealed host and absolute paths before loading helpers. Reject changed input or pre-existing output. Legacy plans and receipt checks stay available. The [verified offline plan](../../Changes/Research/Readers/Comparison/FusionBossNativePlan.md) retains the exact inputs and refuses changed custody. Native execution, full source preservation and writer qualification remain open.                                                                                                                               |
| A14                      | Independent remote compatibility and regression gates                                          | A03; A06 for reader and writer gates                                                                                                                                                                         | jdharcourt            | active   | Exact-revision checks reject stale receipts, shared-reader/writer mistakes and unsupported input through real boundaries                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| A15                      | Unattended operation, reports and forecast pilot                                               | A07, A08b, A14; A10 when enabled                                                                                                                                                                             | Unassigned            | planned  | Two-week operating evidence records recovery, no-progress parking, blockers and verified documents unlocked. Record model spend when enabled                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| A16                      | Broader features and additional CAD families                                                   | A13, A15                                                                                                                                                                                                     | jdharcourt            | blocked  | Each scoped feature/version/route has independent native acceptance; FreeCAD and CATIA use the same contract                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |

A04 and A05 start on the pinned corpus from A02a.
Paired captures from A02c gate paired comparison and native acceptance, not reader integration.
A08 needs the paired recipes from A02b, not the captures that it produces.
A14 starts its controller and corpus gates after A03; its reader and writer gates wait for A06.
A14 is developed alongside the steps it checks.
The [archive steering repair](../../Changes/Research/Readers/Policy/ArchiveSteeringRepair.md) addresses three source violations observed at `7f65ede9`.
Its current-revision hosted verification remains separate from the older checkpoints below.
Any dependent step requiring verification must wait for its applicable gates.
A08 can wait for application access while saved-file research continues.
A10 remains optional and never blocks deterministic operation.
A13 requires actual application evidence and cannot pass in offline-only mode.
A16 is an expansion milestone, not a promise of universal support.

A07's [deterministic inference and queue implementation](../../Changes/Research/Controller/DeterministicInference.md)
passed [hosted process verification](https://github.com/TryUniCAD/Kit/actions/runs/43763760551/job/132964230460)
on saved discovery archives at `ebe6130c`. Qualified A06 paired evidence
remains required for full acceptance.

### A07-ProvisionalHoldoutSelection

Codex owns provisional selection in [PR #403](https://github.com/TryUniCAD/Kit/pull/403)
on `codex/provisional-inference-survivor`. This child is checking. It depends on
the A03 inference session contract and the existing A07 field search and
codec admission gates. When holdout observations refute every rival, the
assessment reports the sole surviving frozen candidate without changing
its ambiguity status for codec admission. See the
[change entry](../../Changes/Research/Controller/ProvisionalHoldoutSelection.md).

The delivery exit requires the collected worker-process regression to select
either candidate at its expected offset and preserve the tie, discovery digest,
candidate identities, counterexamples, and codec admission behavior. PR CI Agg
passed on [`85097f2f`](https://github.com/TryUniCAD/Kit/commit/85097f2f5c71846d5a4fe80d71503361b1317180)
in [job 141062835617](https://github.com/TryUniCAD/Kit/actions/runs/46172181160/job/141062835617).
The PR tracks current-head CI and configured review. The worker-process
regression awaits merge-group execution. The selected rule still requires
replay on independent evidence for qualification because the first holdout
was used to choose it. Full A07 acceptance still requires qualified A06 paired
evidence.

## A02 implementation and remaining evidence

Shared PR head: `Stephen316/Kit:docs/automation-plan` on PR #94.
A02 source checkpoint: `93bbf684c323e28176f7bb329ab04b092e097b37`, consolidated into this PR with its implementation history preserved.
The corpus pins main `74a0bc353421c25f7a6c539897baadf593a05766`.
PR #94 records the original A01–A16 delivery and associated evidence.

| Child ID | Deliverable                                                 | Status   | Evidence or remaining requirement                                                                                                                                                                                                                                                                                                                                                    |
| -------- | ----------------------------------------------------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| A02a     | Hashed native inputs and historical evidence index          | complete | 778 native files, 232 JSON evidence files and two historical notes pinned; remote corpus verification passed at `0dd47cda`                                                                                                                                                                                                                                                           |
| A02b     | Five paired recipes and controlled-variation specifications | complete | Explicit parameters, frames, constraints, edits, analytic expectations, tolerances and reserved family splits; source review and digest checks passed                                                                                                                                                                                                                                |
| A02c     | Independently authored and measured native pairs            | complete | Fusion and SOLIDWORKS captures for P01–P05 recorded. The [SOLIDWORKS capture entry](../../Changes/Research/SolidWorksPairedCaptures.md) links the native files, application build, controls, and edit, rebuild, and reopen evidence                                                                                                                                                  |
| A02d     | Independent qualification and holdout ancestry              | blocked  | The lineage audit verifies 74 files and ten receipts. Licensed SOLIDWORKS readback includes P01, P03 and P04 plus all five [P02 diameter bindings](../../Changes/Research/Workers/SolidWorks/CircleBindingReadback.md). Licensed Fusion P01–P04 was reported on PR #94. Admission of the independent evidence and frozen-rule evaluation remain open. P05 stays reserved for holdout |

Historical measurements retain their original values and failures.
Relative filenames do not establish capture-time hash bindings.
Analytic expectations are labelled separately from observed values.
Zero native pairs are currently qualified; no conversion capability is claimed.
A02 evidence does not establish completion of later steps.
The A02 owner [reserved the supplemental baseline](../../Changes/Research/Controller/SupplementalEvidenceBaseline.md) at `f8a4dc7686dece8d44719b12721105a63864a365` on 2026-11-16.
This new reservation follows existing discovery observations and does not assert an earlier freeze.
Private verifier admission, the complete qualification protocol and P05 holdout evaluation remain separate.
The [sealed public-chain preflight](../../Changes/Research/Controller/PairedEvidenceManifest.md#verification-evidence) was subsequently reported at that exact reserved checkout: all three SOLIDWORKS lanes replayed their raw originals, while Fusion source handoff remained unavailable.
It exited `2`, retained `qualification: not_evaluated` and admitted zero pairs.
The [remote workflow-quality job](https://github.com/TryUniCAD/Kit/actions/runs/43419522392/job/131865721189) passed pinned-object verification and all three process cases at `0dd47cdab9d51d24b87acae61ffb1f174ba44d81`.
That observation completes the A02a–A02b artifact criteria. The A02d audit verified the committed capture bytes and found no exact-byte aliases in the audited tree or the pinned historical corpus.

## A03 implementation and verification

Task branch: `feat/a03-durable-research-controller-20261113`; publication remains on this PR's shared `docs/automation-plan` head.
A03 depends on completed A01, so it can proceed while A02c–A02d wait for captures.
The [controller guide](ResearchController.md) records the implemented protocol and limits.

| Child ID | Deliverable                                             | Status   | Remaining evidence                                                                                            |
| -------- | ------------------------------------------------------- | -------- | ------------------------------------------------------------------------------------------------------------- |
| A03a     | SQLite metadata and immutable hashed artifacts          | complete | Remote persistence, integrity, rollback and schema-upgrade checks passed at `6a846c7d`                        |
| A03b     | Dependency fingerprints and transitive invalidation     | complete | Remote reuse, changed inputs/rules, cycle checks and incremental large-queue execution passed                 |
| A03c     | Claims, leases, bounded retries and exclusive resources | complete | Remote concurrency, interruption recovery, waits, backoff, fencing and resource recovery passed               |
| A03d     | Controller workflow and maintained usage information    | complete | Process workflow and configured approval passed at `eba0ab48`; current PR readiness remains separate          |
| A03e     | Metadata-only lease renewal                             | complete | Twelve controller process scenarios passed at `eba0ab48`, including a 64 MiB payload and corruption rejection |

A03e is the review repair owned by jdharcourt on PR #94.
It removes artifact-content reads from heartbeat renewal while retaining token, deadline and prerequisite checks.
Claims, result submission, status and artifact access retain integrity checks.
The 64 MiB process scenario passed remotely without a schema change.
See [the change entry](../../Changes/Research/MetadataOnlyLeaseRenewal.md).

**A03 design decision:** adopt standard-library SQLite metadata and SHA-256 files in the existing `re/automation/` tree.
Use a local rollback journal, explicit write transactions and full synchronization; do not introduce a second case-variant research directory.
Worker result submission uses the controller protocol, not direct database writes.
No model, CAD worker launcher, decoder integration or neutral schema change is added by this step.
The [remote controller verification job](https://github.com/TryUniCAD/Kit/actions/runs/43427628978/job/131892879264) passed all eleven process scenarios on Python 3.14 at `6a846c7d1a6e144cf04a7c30e32261c7be84ea68`.
Coverage includes 250 completed steps in a 10,000-job chain, 300 individual submissions and schema upgrades, as well as the lifecycle/integrity scenarios.
All verified review findings on that code revision are addressed and its threads are resolved.
The earlier approval was dismissed.
At `eba0ab48`, all 26 displayed checks passed and configured review `5894929093` was `APPROVED` for that exact head.
The [updated workflow-quality job](https://github.com/TryUniCAD/Kit/actions/runs/43467308910/job/132029763989) passed twelve controller scenarios in 71.61 seconds.
All configured findings were resolved.
GitHub separately reported `REVIEW_REQUIRED` under its enforced review rules despite that configured approval.
Current-head PR readiness and deferred merge-group acceptance remain separate from the completed artifact scope recorded here.

## A04 integration and semantic qualification

| Child ID | Deliverable                                          | Depends on                              | Owner      | Status   | Exit criterion or remaining evidence                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| -------- | ---------------------------------------------------- | --------------------------------------- | ---------- | -------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A04a     | Pinned SLDPRT reader and typed neutral serialization | A01, A02a                               | jdharcourt | complete | All 58 pinned parts decoded/reconstructed; strict per-asset success, overwrite and tamper checks passed at `eba0ab48`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| A04b     | Separate field-path evidence and unresolved census   | A04a                                    | jdharcourt | complete | Remote receipts at `eba0ab48` retain native-only content, bytes, codes, diagnostics and unqualified direction/frame mappings                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                              |
| A04c     | Initial profile and variant semantic qualification   | A04a, A04b; independent source evidence | jdharcourt | active   | The [P04 sketch reader](../../Changes/Research/Readers/SolidWorksSketchGeometry.md) matches 66 dimensions, 88 axis bindings and eleven coincidences. The [P04 list replay](../../Changes/Research/Readers/SolidWorksResolvedEntry.md) verifies the cap, termination and depth. The [P01/P03 replay](../../Changes/Research/Readers/SolidWorksRectangularPlaneEvidence.md) verifies both YZ supports, signed boss geometry and the ordered operands of 28 dimensions, 56 line-axis relations and fourteen coincidences. The [public reader](../../Changes/Research/Readers/SolidWorksPublicSketchSupport.md) resolves ordinary P01/P03 placement from the saved typed support. The P03 boss reader retains the exact profile, direction and depth source, including the 10 mm depth on the inch-display capture. The public rectangle reader retains [saved axis relations and origin coincidence](../../Changes/Research/Readers/SolidWorksPublicSketchGeometry.md). The ordinary P04 reader follows the [saved centering dependency slots](../../Changes/Research/Readers/SolidWorksCutCentering.md) to both resolved sketch owners. The [P04 outer rectangle and Boss](../../Changes/Research/Readers/SolidWorks/SolidWorksOuterRectangle.md) retain the two source streams and the authored dimensions. The [public cut record](../../Changes/Research/Readers/SolidWorks/SolidWorksCutOperation.md) preserves the resolved target and termination. The [cut perimeter and saved face](../../Changes/Research/Readers/SolidWorks/SolidWorksCutFacePlacement.md) now enter the normal neutral document. The [CutSketch constraints](../../Changes/Research/Readers/SolidWorks/SolidWorksCutDimensionRoles.md) retain their ordered operands and distinguish driving sizes from equation-owned offsets. The [active partition](../../Changes/Research/Readers/SolidWorks/SolidWorksActivePartition.md) supplies the saved SOLIDWORKS body and its topology. Independent editable acceptance remains open |

The [reader guide](SolidworksResearchReader.md) defines the command and its research-only receipt.
A04a–A04b do not close A04c or qualify native conversion.
The reader does not infer missing constraints, repair the SDK mappings, launch applications or execute models.
A04c needs independent source inventories and distinguishing evidence rather than agreement with the same reader.
The [licensed two-body scope replay](../../Changes/Research/Readers/SolidWorks/SolidWorksLicensedCutScope.md) reads the three accepted SOLIDWORKS controls from Config-0 through the resolved Cut footer. The [public adapter](../../Changes/Research/Readers/SolidWorks/SolidWorksScopedNeutral.md) projects both saved bodies, both Bosses, the face-attached Cut and its authored scope. All three public reads matched the independently measured volumes, centroids and topology counts. Bidirectional acceptance remains open.
The [configuration replay](../../Changes/Research/Readers/SolidWorksConfigPresentation.md) derives length units, views, dimension styles, table and label settings, geometric tolerance frames, environment, views, managers and inline regions through the final part fields. The [packaged configuration map](../../Changes/Research/Readers/SolidWorksOrdinaryConfigMap.md) opens the ordinary resolved list through its saved counter. The [packaged plane reader](../../Changes/Research/Readers/SolidWorksArchivePlaneRefs.md) reads typed local components, placements and principal datums on the shared archive cursor. All fourteen P01/P03 sources reached the profile boundary and preserved their saved datum IDs and axes. Hosted API coverage checks the neutral support and its raw four-byte provenance. The [sketch presentation replay](../../Changes/Research/Readers/SolidWorksSketchRegionRecords.md) follows all 36 sketch bodies through counted displays and the region return.
Its blocked status does not prevent A05 integration or A08a implementation.
The updated workflow-quality job passed all three reader scenarios in 60.15 seconds with 58 decoded and zero rejected.
The earlier sequential process harness took 172.97 seconds on `7f8a7425`; these are CI observations, not a universal speed guarantee.
A05 is claimed separately below.
A08a process gates passed at `c1c3fcce`; see the [supervisor guide](ResearchSupervisor.md).
A08b bounded logging, restart cleanup and resource controls passed eleven Linux process scenarios at `b86f30c7`.

## A05 integration and semantic qualification

| Child ID | Deliverable                                                        | Depends on                              | Owner      | Status   | Exit criterion or remaining evidence                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                         |
| -------- | ------------------------------------------------------------------ | --------------------------------------- | ---------- | -------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A05a     | Pinned F3D/F3Z reader, run summary and typed neutral serialization | A01, A02a                               | Stephen316 | complete | Five remote scenarios passed at `c1c3fcce`: 714 inputs, 12 strict, 685 partial and 17 rejected                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| A05b     | Exact per-file outcome gate                                        | A05a                                    | jdharcourt | complete | Full report pinned at `480d9d3a`; exact 714-file baseline passed all five reader scenarios again at `22a59e68`                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| A05c     | Initial profile and variant semantic qualification                 | A05a, A05b; independent source evidence | Stephen316 | active   | The [P01 rectangle replay](../../Changes/Research/Readers/FusionRectangleSketchEvidence.md) verifies six plane and operand sets. The [P03 boss replay](../../Changes/Research/Readers/FusionBossProfileEvidence.md) binds eight bosses to measured loops and [signed directions](../../Changes/Research/Readers/FusionBossDirectionEvidence.md). P04 replay verifies [selected contours](../../Changes/Research/Readers/FusionCutSketch/FusionCutProfileEvidence.md), [boss-edge projections](../../Changes/Research/Readers/FusionCutProjectionEvidence.md), [center expression bindings](../../Changes/Research/Readers/FusionCutSketch/FusionCutCenterEvidence.md) and ownership of [110 relations and 66 dimensions](../../Changes/Research/Readers/FusionCutSketch/FusionCutRelationEvidence.md). The partial reader carries [44 saved cap-edge projections](../../Changes/Fusion/Adapter/FusionSavedCapRim.md) and the [saved Cut result topology](../../Changes/Fusion/Adapter/FusionSavedCutBody.md) over eleven variants. Fresh native readback and editable acceptance remain open |

The [reader guide](FusionResearchReader.md) defines the command, its run summary and its research-only receipts.
A05a uses the strict SDK reader first and accepts the partial legacy reader only with an explicit option.
A05a does not close A05b or A05c or qualify native conversion.

`A05c-FusionSavedMaterialProperties20261126` is owned by the Fusion worker on `codex/fusion-saved-material-properties`, based on the saved configuration work in [PR #331](https://github.com/TryUniCAD/Kit/pull/331). The [authored material delivery](https://github.com/TryUniCAD/Kit/pull/333) records source-free typed material mechanics, thermal and finish data with exact ownership and readback. Keep the saved aliases, textures and mappings explicitly unresolved until supported. Require independent authored edits and structural refusal controls. Native verification and public writer admission stay open.

`A05c-FusionDistinctMaterialAppearances20261126` is owned by the Fusion worker. The [delivery](https://github.com/TryUniCAD/Kit/pull/337) at `a9de3acc12` preserves distinct typed body and physical-asset appearances for the scoped source-free edits. Eight replays and sixteen refusal cases passed. Legacy textures and native verification remain open.

The [typed Fusion texture-placement delivery](https://github.com/TryUniCAD/Kit/pull/341) at `679e0d61d5` measures source-free generation and reprepare of the supported Design mapping origin. Full mixed texture interpretation and licensed target acceptance remain open.

`A05c-FusionMaterialFolderJson` is owned by the Fusion worker, based on the saved configuration work in [PR #331](https://github.com/TryUniCAD/Kit/pull/331). It registers the existing package folder in typed JSON and checks exact actual strict resource archive serialization and the package contract. The [implementation](https://github.com/TryUniCAD/Kit/pull/336) at `93ae0c59d4` passed six strict archive, public JSON and guard cases. The read-only status and writer admission stay unchanged.
A05c needs independent source inventories and distinguishing evidence rather than agreement with the same reader.
The public Fusion partial reader now carries the [saved principal-plane identity](../../Changes/Fusion/Adapter/FusionPrincipalSketchSupport.md) and [signed axis-dimension operand order](../../Changes/Fusion/Adapter/FusionAxisDimensionOrder.md) into the neutral document. The hosted archive step passed all 25 checks at `fa7e92d8`. The partial reader also preserves the [saved point coincidence arguments](../../Changes/Fusion/Adapter/FusionPointCoincidence.md). Its three public-reader cases passed at `011ddb8b`. The latest reader also checks the [saved selected-profile proxy and descriptor](../../Changes/Fusion/Adapter/FusionOwnedProfileSelection.md) for the witnessed P03 and P04 extrusion layouts and projects the [historical P04 cut target body](../../Changes/Fusion/Adapter/FusionCutTargetSelection.md). Those cases passed on `b6ce2ec9`. The [P04 sketch's saved face recipe](../../Changes/Fusion/Adapter/FusionSketchFaceProvenance.md) passed its hosted checks at `f15b9cea`. The partial reader now joins that recipe to the [exact saved face occurrence](../../Changes/Fusion/Adapter/FusionSavedFaceOccurrence.md) on the verified prior body. It reads the [saved blind and through-all cut ends](../../Changes/Fusion/Adapter/FusionSavedCutEnds.md) and retains the [projected origin and center expression operands](../../Changes/Fusion/Adapter/FusionSavedCutCenter.md). All eleven saved P04 controls corroborate these reads. Hosted public checks, fresh licensed readback and editable acceptance remain open. [Hosted archive checks](https://github.com/TryUniCAD/Kit/actions/runs/43728415623/job/132855298357)
See [the change entry](../../Changes/Research/PinnedFusionReader.md).

### A05a-DecodeEfficiency

Codex owns the strict Fusion decoding and receipt efficiency follow-up on `codex/fusion-decoder-efficiency-pr`.
Delivery PR is [#280](https://github.com/TryUniCAD/Kit/pull/280).
It depends on the A05a pinned reader and A05b exact outcome contract.
The exit requires byte-exact neutral documents, equivalent receipts, unchanged refusal diagnostics, measured offline timings, and current-head PR checks and review.
Offline verification matched 16 reader outcomes and preserved the ordered native profiles.
Three pinned strict inputs had 11% to 15% lower median receipt times.
Native read medians were mixed.
The [change entry](../../Changes/Research/Readers/Fusion/FusionDecodeEfficiency.md) records the implementation and evidence.

### A05c-FusionSavedCuboid20261125: vendor-resaved cuboid reading and writing

The Codex Fusion encoder worker owns this active task on `codex/fusion-saved-cuboid-roundtrip`.
[PR #299](https://github.com/TryUniCAD/Kit/pull/299) delivers the read-only reader and is checking.
Merge follow-up for native stack 350 is owned by jdharcourt through Codex session
`t3-10ae21c3-ad5226f86b82651c` on `fix/merge-stack-350-20261129`.
Its bounded scope is conflict, CI and configured-review repair followed by authorized native queue acceptance
for PR #299 and stack members #303, #307, #313, #318, #326, #327, #331, #333, #337, #341 and #344.
The existing research owner and native-resource claims remain in place; this follow-up uses no CAD host.
The merge exit requires each delivery to be verified merged into main after its applicable gates pass.
Bounded queue repair `A05c-SavedCuboidCollection20261130` is in progress under jdharcourt through Codex in the ordered-approval session on `fix/pr299-test-collection-20261130`, delivered through PR #299. It depends on head `404e4a9e99610f8e7f1ae216e24894c7a038c1d6` and addresses only the duplicate test-module basename that rejected queue candidate `f7d9d0d59189f1e805847abbdccdec23f14c2729`. Exit requires complete-suite collection and acceptance on the repaired candidate. The existing merge-follow-up and research owners remain responsible for their broader scopes; no native resource is used. Project synchronization remains pending because the token lacks project scope.

Main `7154eb154fa58e591d74f5ec1d1eb8c7d62bdf61` is integrated through regenerated planning outputs.
The subsequent `54e4a19ce6539ca69fcaeb2e7507bb3770f5c32e` main update includes the merged complete-source reviewer repair from PR #416.
Its two generated planning conflicts were reconstructed with the unchanged trusted generator.
The capture preparation repair preserves requested decimal text rather than first rounding to a float.
Queue candidate `22123829bf5ae2413478de4f73728fcf93c0fdb5` reached execution and exposed stale datum-verifier guard imports plus a reviewer container authentication probe that measured a public WebSocket connection failure instead of rejection. The verifier now uses current source imports and ordinary-caption mode; its sealed output digest is unchanged. The probe uses a controlled HTTP 401 with the pinned real client and retains all isolation, startup and rejection assertions. Fresh head review and full native queue acceptance remain required.
Queue candidate `a564970cee8684f3d4a8e81c406fa482aa33ca10` failed CodeQL at the environment-selected container test branch and an unused import. The delegated Codex repair on `fix/pr299-codeql-auth-fixture` separates the explicit container entry point and retains authentication, TLS and isolation assertions. The ordinary bundle process passed locally; Docker and CodeQL acceptance remain pending on a fresh candidate. This bounded repair uses no CAD resource and remains in progress under the existing merge-follow-up owner.
Ordered propagation now uses `fix/stack350-propagation-20261130` in the existing registered repair checkout under the same jdharcourt merge-follow-up claim. PR #303 integrates root `ce2a5873ab09687a21eb06831914e91eba583df9`; tested code `4efd9f600d456187deebf9da910e623423f231d5` preserves the recorded Design report digest and passes eight reader/CLI process cases. Downstream propagation, current-head reviews and native queue acceptance remain open. No CAD resource is claimed.
Ordered upper-stack integration uses `fix/fusion-chain-integration-20261130` in the existing exclusive checkout under the same jdharcourt Codex session `t3-10ae21c3-ad5226f86b82651c`. PRs #313 through #344 retain their individual bounded scopes. The [integration evidence](../../Changes/Research/Verification/FusionStackIntegration.md) records the exact offline tested revisions; current-head CI, configured approval and native queue acceptance remain pending. No native resource is claimed.
PR #333 review repair retains the existing bounded material scope under this merge-follow-up owner. Tested code `a20c408051b576598688ae7eeaeefa375605cbe4` canonicalizes redundant directional expansion and passes seven material CLI/readback cases in 40.19 seconds, after reproducing the original rejection. [Finding and limitations](../../Changes/Research/Encoder/SavedState/FusionAuthoredMaterialProperties.md) retain native acceptance as unmeasured; configured re-review, upper dependency propagation and queue acceptance remain open. Fixture follow-up `ae1d8af2b27e3505cbc824b7aab29d5ec071c7b6` passes full material-directory Pyright, Mypy on eleven files, and the mapping CLI case in 9.60 seconds; it preserves the same material behavior.
Live organization-project synchronization is pending because the available token lacks project scope.
The saved-graph writer and independent native acceptance remain open.
The [saved cuboid display-order contrast](../../Changes/Research/Encoder/FusionSavedCuboidDisplayOrder.md)
regenerates the history association from persisted typed JSON for two measured source states.
The [height-edit leaf bounds probe](../../Changes/Research/Encoder/FusionSavedCuboidHeightLeafBounds.md)
matched 18 role-bound display leaves across three saved height changes.
The [generated body graphics contrast](../../Changes/Research/Encoder/FusionGeneratedCuboidBodyScene.md)
combines source-free authored parts with an owner-bound scene on three requests.
The [strict JSON height-edit probe](../../Changes/Research/Encoder/FusionStrictSavedCuboidHeightEdit.md)
reproduces the frozen edited bytes after complete original-state verification.
The [face material journal codec](../../Changes/Research/Encoder/FusionFaceMaterialJournalAttribute.md)
retains measured owner and tag links without enabling public face-style admission.
The [fixed corner line normal repair](../../Changes/Fusion/Adapter/FusionFixedCuboidPlaneSense.md)
admits five additional exact native archives through strict readback.
The [typed face appearance owner](../../Changes/Research/Encoder/FusionFaceAppearanceOwner.md) preserves exact reference records in three styled saves.
The same-source scene omission reopened with matching camera, face appearance and pixels. The generated graphics candidate stalled during native import.
The [fixed cuboid face appearance reader](../../Changes/Fusion/Adapter/FusionSavedCuboidFaceAppearance.md) verifies strict SDK and CLI preservation of the measured styled cases.
The [resaved parameter observer rule](../../Changes/Fusion/Adapter/FusionFixedCuboidResavedObservers.md) verifies all six native edited and restored archives through strict SDK and CLI JSON. The shared integration suite covers the exact native fixture, five malformed observer contrasts and the ordinary authoring process.
Three exact independently generated scene-free cuboids passed the native geometry lifecycle. Viewport picking, extended presentation, previews and styled candidate acceptance remain open.
This is partial writer evidence. Saved-scene generation, material and preview preservation, and the held-out writer exit remain open.
Dependencies are A05c, A11c, and the [research round-trip command in PR #297](https://github.com/TryUniCAD/Kit/pull/297).
The scope is the supported vendor-resaved constrained cuboid family.
The exit requires exact saved-state reading and deterministic native generation from JSON alone.
Independent source controls and held-out native open, edit, rebuild, save, and reopen evidence remain required.

## A05c-FusionOffsetReader20261127

Codex owns this checking production-reader extension on `feat/fusion-offset-sdk-reader-20261127`, based on fresh main `91a73de348894a5791a51b977cd6fe0fe677a617`.
Dependencies are A05a/A05c, the signed-offset native campaign on PR #395, the existing typed native graph and circular journal/snapshot proof, and the shared CLI/test planner.
The child claim is recorded on PR #94; delivery is [PR #396](https://github.com/TryUniCAD/Kit/pull/396).
Scope is identity-XY single-circle, untapered NewBody, positive unequal two-sided distance extents and an independently owned signed OffsetStart.
The [package](../../../re/Fusion/OffsetAdmission20261127/README.md) pins both native source groups, production candidates, reader outcomes and retained failures.
The first candidate `23be702fd32d3092d98974c725bcc9d3b95fe0ee` admits 109 XY files, preserves 30 placement refusals and passes 1,447 native geometry/role/receipt comparisons.
Final binding decomposition `7ce58d3962f89c5c184e1fd993126e4927f9d73d` repeats 109 strict reads, 30 refusals and 1,447 passing comparisons; all sixteen prior-corpus documents retain their baseline hashes.
All graphs retain read-only status; no writer, target acceptance or broader frame/operation/taper support is added.
The local integration run at `e1bd1b2a5dada493309f5b94e0f2a8b4561d4f30` passes all 64 SDK/CLI/archive/export cases; independent production and provenance audits are complete, including refusal-control provenance repair.
Current-head hosted CI and configured approval remain required; the configured review service reports exhausted credits.
Exit requires current-head CI/review and preserves broader source and target acceptance gaps.
The [change entry](../../Changes/Fusion/Readers/FusionOffsetStartReader.md) records usage and limits.
Planning PR #392 is merged; this existing child is linked in [repository planning](../../Planning/Links.json). Remote project synchronization remains pending because the available credential lacks project read access.
The 2026-11-28 queue repair retains this same child, owner and delivery branch. Its entry was moved beside the A05 reader work to avoid the independent PR #395 insertion; no decoder or worker behavior changes. Requeue requires fresh current-head CI and configured approval. The prior 68 passing PR checks do not qualify the repaired head or queue candidate.

### A05c-FusionLegacyAppearanceDescriptor20261126: legacy appearance property streams

Status is blocked for the complete legacy appearance declaration and package scope.
The existing Fusion encoder swarm worker 3 claim is retained, with verified delivery author Stephen316.
Delivery is [PR #344](https://github.com/TryUniCAD/Kit/pull/344) on `codex/fusion-legacy-appearance-descriptor`, dependent on the scoped distinct-owner and texture work in PRs #337 and #341.
The [owning research record](../../../re/Fusion/LegacyBodyAppearance/Task.md) separates the measured logical streams from the unfinished descriptor and package exit.
The property-stream evidence at `b83d253b1876d027655e79384058ebd5b9a0dda5` covers three fresh-process cases, all 48 named values, exact binary64 and absent-link encodings, a glossiness contrast and eight malformed-input refusals.
Complete declarations, resource and catalog semantics, alias and physical bindings, independent native acceptance and a qualified held-out positive remain open.
The explicit planning task and appearance-scope link retain those boundaries; no whole appearance-family acceptance is claimed.
Codex session `t3-200d02f6-b33e332937145a5b` owns only the bounded planning and authorized merge follow-up for jdharcourt.
That follow-up uses no native CAD resource and exits after current-head CI, configured approval, native queue acceptance and verified merge.
Native organization-project synchronization remains pending because the available credential lacks project scope.

## A05c-FusionOffsetReader20261127

Codex owns this checking production-reader extension on `feat/fusion-offset-sdk-reader-20261127`, based on fresh main `91a73de348894a5791a51b977cd6fe0fe677a617`.
Dependencies are A05a/A05c, the signed-offset native campaign on PR #395, the existing typed native graph and circular journal/snapshot proof, and the shared CLI/test planner.
The child claim is recorded on PR #94; delivery is [PR #396](https://github.com/TryUniCAD/Kit/pull/396).
Scope is identity-XY single-circle, untapered NewBody, positive unequal two-sided distance extents and an independently owned signed OffsetStart.
The [package](../../../re/Fusion/OffsetAdmission20261127/README.md) pins both native source groups, production candidates, reader outcomes and retained failures.
The first candidate `23be702fd32d3092d98974c725bcc9d3b95fe0ee` admits 109 XY files, preserves 30 placement refusals and passes 1,447 native geometry/role/receipt comparisons.
Final binding decomposition `7ce58d3962f89c5c184e1fd993126e4927f9d73d` repeats 109 strict reads, 30 refusals and 1,447 passing comparisons; all sixteen prior-corpus documents retain their baseline hashes.
All graphs retain read-only status; no writer, target acceptance or broader frame/operation/taper support is added.
The local integration run at `e1bd1b2a5dada493309f5b94e0f2a8b4561d4f30` passes all 64 SDK/CLI/archive/export cases; independent production and provenance audits are complete, including refusal-control provenance repair.
Current-head hosted CI and configured approval remain required; the configured review service reports exhausted credits.
Exit requires current-head CI/review and preserves broader source and target acceptance gaps.
The [change entry](../../Changes/Fusion/Readers/FusionOffsetStartReader.md) records usage and limits.
Planning PR #392 is merged; this existing child is linked in [repository planning](../../Planning/Links.json). Remote project synchronization remains pending because the available credential lacks project read access.
The 2026-11-28 queue repair retains this same child, owner and delivery branch. Its entry was moved beside the A05 reader work to avoid the independent PR #395 insertion; no decoder or worker behavior changes. Requeue requires fresh current-head CI and configured approval. The prior 68 passing PR checks do not qualify the repaired head or queue candidate.

## A06 comparison implementation and qualification

### A06g-BulkDecodedComparison: standalone bulk command

Codex delivered the [standalone bulk comparison command](../../Tasks/CompareDecodedDocuments.md) in [PR #273](https://github.com/TryUniCAD/Kit/pull/273).
Dependencies are the existing A06a comparator and interchange codec, integrated through merged PR #158 (`22075ee5e77c3db9b56bd8c2bc8c415d6baf237d`).
Scope is bulk comparison of existing decoded JSON, directory or manifest pairing, retained correspondence evidence, and outcome summaries.
The exit requires process evidence for matching, differences, ambiguity, invalid inputs, unit declarations, output preservation, CI and review.
The [final source audit](https://github.com/TryUniCAD/Kit/actions/runs/45186955636) passed all 50 bulk process cases on `0a137c5e`.
Status is complete for the standalone command. The [merge-group checks](https://github.com/TryUniCAD/Kit/actions/runs/45215523176) passed on `12b98c78`, the merged revision.
This scope does not change decoder behavior, complete A06b qualification, or establish native conversion acceptance.

#### A06g CLI follow-up

Codex owns the shorter research command on `codex/bulk-comparison-cli`.
Delivery is [PR #275](https://github.com/TryUniCAD/Kit/pull/275), now targeting `main` after [PR #273](https://github.com/TryUniCAD/Kit/pull/273) merged as `12b98c78`.
The scope is positional folders, manifest mode, shared explicit units, short output syntax, trusted checkout dispatch and unified copies for exact resolved pairs.
The exit requires installed-command process evidence for both pairing modes, copy provenance and refusal, older checkout diagnostics and current-revision CI and review.
See the [bulk comparison CLI change](../../Changes/Commands/BulkComparisonCli.md).

### Existing comparison implementation

The [portable graph comparator](../../Changes/Research/Readers/Comparison/SemanticGraphComparison.md) reads sealed neutral documents through the actual codec and validator.
It compares typed fields and dependency roles, normalizes explicitly declared quantities and retains ambiguous correspondences.
Unclassified references, unsupported domains and exhausted budgets cannot produce equality.
The [guide](SemanticComparison.md) defines its input seals, bounds and research-only result scope.

| Child ID               | Deliverable                                                           | Owner                 | Status   | Remaining evidence                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| ---------------------- | --------------------------------------------------------------------- | --------------------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A06a                   | Bounded portable graph projection, matching and process command       | jdharcourt            | checking | Static checks passed; hosted process execution remains required                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| A06b                   | Independently qualified equal, different and ambiguous native pairs   | jdharcourt            | blocked  | A02d evidence admission, frozen rules and A04/A05 source inventories remain required; zero pairs qualified                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| A06c                   | Controller comparison worker and immutable report artifacts           | jdharcourt            | checking | The [worker](../../Changes/Research/Controller/SemanticComparisonWorker.md) implements the existing protocol; hosted controller process execution remains required                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| A06d                   | Native reader artifacts chained into comparison jobs                  | jdharcourt            | checking | The [reader bridge](../../Changes/Research/Readers/Comparison/NeutralReaderWorker.md) preserves full codec documents and source evidence; hosted native-file/controller process execution remains required                                                                                                                                                                                                                                                                                                                                                                                                                                     |
| A06d-P03DirectionOwner | Bounded source-reported P03 Boss direction-axis ownership observation | Shared encoder worker | checking | [PR #329](https://github.com/TryUniCAD/Kit/pull/329) from `codex/p03-direction-owner-evidence`. Depends on A06d comparison, [PR #121](https://github.com/TryUniCAD/Kit/pull/121) reader at `c0a401a607` and [PR #325](https://github.com/TryUniCAD/Kit/pull/325) generated evidence. Require source-bound unique Boss, sketch, principal direction and native span on both archives. The [tested observation](../../Changes/Research/Readers/Comparison/ConstrainedBossDirectionOwner.md) binds both local owners. Contradictions produce no ownership observation. Retain all unresolved findings, comparison status and qualification gates. |
| A06e                   | Recovered Fusion raw-chain supplemental admission                     | Codex                 | complete | Original sealed Phase A/B replay passed through the public preflight; missing SOLIDWORKS custody and zero qualified pairs remain explicit                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                      |
| A06f                   | Typed native driving roles and value-preserving graph correspondence  | Codex                 | complete | Local decoder/codec and process corrections verified at the commit containing this entry; A06b remains blocked with zero qualified pairs                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                       |

The local A06b follow-up starts from PR #158 head `5018f106b8287c83756233c677cc155e8b963357` on `codex/pr158-pair-qualification`.
The original Fusion source handoff and corrected private run were recovered from their existing task custody.
The [recovered admission change](../../Changes/Research/Controller/Admission/RecoveredFusionEvidence.md) records replay scope and the public verifier contract.
The SOLIDWORKS raw chains, coordinated manifest, frozen-rule evaluation, and independent equal/different/ambiguous case adjudication remain required.
Native ambiguous evidence cannot be replaced by synthetic duplicated graph candidates.
The source recovery and supplemental observation do not complete A06b or qualify a conversion.

A06f is the bounded implementation in the commit containing this entry, delivered through PR #158.
The [typed dimension-role correction](../../Changes/Fusion/Adapter/FusionLinearDrivingRoles.md) promotes only uniquely bound, validated native driving dimensions; the [correspondence correction](../../Changes/Research/Readers/Comparison/NativeDirectionMatching.md) preserves unique equal line fields before neighborhood preferences.
An independent local replay of the sealed Fusion Phase B observations checked 28 native driving dimensions and 56 ordered targets across fourteen P01/P03 discovery archives.
The final local 151-case process sweep passed decoder/codec, role safety, radial compatibility, public rectangle, semantic comparison, worker, and native-reader bridge controls.
The direct P03 direction comparison retains all eight loop-reference differences, signed depth and body-bound differences, and all seventy unresolved source issues.
These are local results, not a fresh native application run or hosted acceptance.
A06f depends on the recovered A06e evidence and existing typed decoders; its exit condition is the bounded corrections and focused local verification recorded above.
The SOLIDWORKS raw chains remain unavailable within the searched repository, reachable-history, compressed-asset, and linked Windows CI artifact scope; this is not a claim of global nonexistence.
A06b remains blocked with zero qualified pairs, and its profile semantics, coordinated manifest, frozen-rule evaluation, genuine native ambiguity, hosted checks, target acceptance, and held-out requirements remain open.

Observed graph equality does not qualify a reader, writer or native conversion.
The [sketch-reference repair](../../Changes/Research/Readers/Comparison/SemanticSketchReferences.md) recognizes a definition-free reference to a unique declared sketch in both graph projection and reader inventory, retaining operation-definition and unresolved-target findings.
The [primitive-domain repair](../../Changes/Research/Readers/Comparison/SemanticValueDomains.md) keeps malformed or unknown parameter value kinds unresolved.
These A06a/A06d source repairs remain checking hosted process execution.
The [source-bound private P03 controller observation](../../Changes/Research/Readers/Comparison/NeutralReaderWorker.md#verification-evidence) records three strict reads and two dependent comparisons at `7317092e37f52d6bfc3f26449e2b16a5bd82e86b`, now preserved in the shared ancestry.
All five completed on their first attempts; the operator reopened and hash-checked five result/receipt pairs and eight artifacts.
The reports remained `different` and `ambiguous`, with semantics unverified and native acceptance unestablished.
This observation does not replace current-head hosted A06c/A06d checks or A06b qualification.
The subsequent [fresh P03 replay at `880bf0be`](../../Changes/Research/Readers/Comparison/SemanticSketchReferences.md#verification-evidence) removed only the false sketch-definition finding in both reader inventories and dependent comparisons, retaining `different` and `ambiguous` results and preserving the original `7317092e` run.
A07 acceptance and A09 continue to depend on A06b.

### A06d-NativeSketchOwnership: saved SOLIDWORKS sketch ownership in comparison

The Codex shared encoder worker owns this checking task on `codex/native-sketch-ownership`.
Delivery is [PR #302](https://github.com/TryUniCAD/Kit/pull/302), based on the [encoder round-trip branch in PR #297](https://github.com/TryUniCAD/Kit/pull/297).
The task depends on A04c typed saved source reads, A06a comparison, and A06d reader evidence.
[PR #121](https://github.com/TryUniCAD/Kit/pull/121) retains ownership of its SOLIDWORKS reader changes.
The exit requires a real comparison report that relates one uniquely typed sketch to its same-source native timeline owner.
The report must preserve ordered constraint references and keep the original unresolved findings and verdict.
The P01 and P03 sources remain discovery evidence. Independent source inventory and native acceptance remain open.
The [change entry](../../Changes/Research/Encoder/NativeSketchOwnership.md) records the observed report and comparison boundary.

## A09 scoped codec research

Stephen316's accepted research constructs the [two configured atom owners](../../Changes/Research/Writers/SolidWorks/Boss/SolidWorksTwoPadConfigAtoms.md), the upper sketch's [ordered same-length relation](../../Changes/Research/Writers/SolidWorks/Boss/SolidWorksTwoPadEqualRelation.md) and the earlier boss's [cap and boundary occurrences](../../Changes/Research/Writers/SolidWorks/Boss/SolidWorksTwoPadCapRefs.md).
These scoped constructors retain caller-supplied ownership and allocation state; their entries distinguish saved-control observations from independently generated record controls.
They do not establish a complete two-pad archive or qualify A09.

The cap constructor starts after the enclosing face header.
The [matched-owner component prefix](../../Changes/Research/Writers/SolidWorks/Boss/SolidWorksTwoPadFaceComponent.md) now derives the component flags and atom references from the native ownership rules, while the selected earlier kernel-face handle and live candidate inventory remain open.
The upper sketch, joined kernel and rollback ownership, two-atom resolved composition and configuration-cache bindings remain construction dependencies.
The [scoped ghost and relation managers](../../Changes/Research/Writers/SolidWorks/Boss/SolidWorksTwoPadGhosts.md) emit the two inline point records and following empty relation manager; the separate ghost-partition stream and whole-package integration remain open.
A06b/A07 proof, complete donor-free generation and licensed load, independent edits, rebuild, save and fresh reopen remain required.

## A11 Fusion writer research

| Child ID                      | Deliverable                                                                   | Owner                      | Status   | Remaining evidence                                                                                                                                                                                                                                |
| ----------------------------- | ----------------------------------------------------------------------------- | -------------------------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A11a                          | Explicit directly owned dimensions in the scoped positive-XY Boss constructor | jdharcourt                 | checking | The [real-stage authoring composition](../../Changes/Fusion/Authoring/FusionDirectDimensionAuthoring.md) replaces temporary profile changes and shared-function replacement; hosted Boss and historical Origin process execution remains required |
| A11b                          | Native writing from qualified portable graphs                                 | jdharcourt                 | blocked  | A06b/A09 evidence, complete required-semantic admission and licensed target acceptance remain required; the public writer guard remains enforced                                                                                                  |
| A11-FusionMeasuredPublication | Exact measurement binding for public Fusion cuboid output                     | Codex Fusion writer worker | blocked  | [PR #406](https://github.com/TryUniCAD/Kit/pull/406) needs fresh material-matched native controls and candidate acceptance, current-head hosted checks and review, and authorized merge-group acceptance                                          |

The [#318 generated snapshot lifecycle](../../Changes/Research/Encoder/SavedState/FusionGeneratedCuboidSnapshot.md) is owned by Stephen316 and depends on the saved snapshot ownership work in [#313](https://github.com/TryUniCAD/Kit/pull/313). The historical index reports twelve native stages and nine strict saved-file readbacks, but the original receipts and their storage location have not been recovered. Native geometry, driving-edit and material qualification is blocked pending recovery and audit or a new measured campaign. Graphics, preview, face selection and public publication remain A11b exit requirements. The index retains reported identities and summaries only; its status is unverified_missing_originals.

The [source-derived Boss probe](../../Changes/Research/Readers/Comparison/FusionSourceBossProbe.md) retains four measured discovery controls and the exact parameter, geometry, material and archive checks.
The reported separate 37 × 21 × 11 mm feasibility case supports the composition change, not native application acceptance of this revision.
The owned licensed witness still needs driving edits, restoration, rebuild, save and fresh-process reopen with healthy controls.
Neither the scoped constructor nor its observation receipt closes A11 or qualifies a conversion route.

### A11-FusionMeasuredPublication

Status is blocked on native acceptance. The Codex Fusion writer worker owns
`codex/fusion-writer-native-measurement` and [PR #406](https://github.com/TryUniCAD/Kit/pull/406).
This child depends on A11c, the encoder oracle receipt, and the qualified public Fusion constructor.
It covers the exact offline publication of one constrained, origin-based untapered cuboid.
A fresh licensed Fusion oracle is required for new candidate bytes.
The [retained Fusion 2706.1.17 evidence](../../../re/Fusion/WriterMeasurement/README.md)
records exact candidate geometry, edits and reopen. The candidate material and
density differ from the independently authored controls in both cases. The SDK
re-emits the same unqualified bytes and refuses strict publication before output
mutation. Fresh independent controls and material-matched candidate evidence are
required to advance this child.
Current-head hosted CI, configured review and authorized queue acceptance remain open.
Other profiles, auxiliary-bearing vendor saves, qualified cross-format routes and wider A11 generation remain open.

T3 Code Codex `/root` repairs the queue fixture on `fix/pr406-conflicts-20261130` after candidate `adba5f99998b0d500bf5a8ab2abd4328629adf7c` correctly refused unmeasured strict publication in JSON test setup. The [pinned inspection fixture](../../Changes/Fusion/Adapter/NativeEvidence/DirectJsonNativeFixture.md) preserves strict refusal and complete JSON readback. All 14 selected SDK cases passed in 11.56 seconds; native measurement qualification and current-head queue acceptance remain pending. The subsequent accepted CI rollout from PR #448 at `c76180535669afa6000769245aff6b9001e8be2f` is integrated without changing its pre-enrollment or candidate gates; planning outputs are regenerated from both source histories. Native project synchronization is unavailable.

The later candidate `67a5e68ac579dfeaf32eb4d5fea557e439b2516f` exposed additional unmeasured fixture writes in calibration and CLI processes. The [unqualified generation repair](../../Changes/Research/Encoder/Generation/FusionUnqualifiedCandidates.md) preserves strict publication and complete offline process assertions while restoring research preparation and deterministic candidate emission. All 57 selected calibration, SDK, CLI and planning process cases pass, including the 14 installed encoder cases and eight generated-input cases at `621d4bb8ce38bce7d39f7efd44124ebd1683e4f7`. Candidate `626c2372c949f89316817351c8b887cea7354b0f` subsequently exposed the remaining implicit CLI success expectation in `CheckBadFiles`; its [compatibility repair](../../Changes/Research/Encoder/Generation/FusionUnqualifiedCandidates.md) retains exact-byte generation, explicit-format routing and occupied-destination refusal. All 17 affected CLI rejection process cases pass in 21.80 seconds at `cdd16475c6aa148cc4798f332339266bafcfb470`; the broader command matrix was interrupted after 133 passing cases and does not establish full acceptance. Current-head hosted review and queue acceptance remain pending. No native qualification or parent completion is claimed. Native project synchronization remains unavailable.

T3 Code Codex `/root` integrates accepted reader PR #396 at main `674af69c779e92bd936d917728331047c3ae20f9` on `fix/pr406-conflicts-20261130`. The later register-only integration preserves accepted PR #367 at `daa55e83a15e08c33b0ba95c8ac3f4632ae6fb2c`; product sources and acceptance assertions are unchanged from green head `d91517d603137f92211a28b00799629121c628a9`. Planning views are regenerated from both source histories and pass freshness checks. The receipt safeguard is unchanged; native acceptance remains blocked as recorded above. Fresh current-head checks, review and queue acceptance are pending. Native project synchronization remains unavailable because the credential lacks `read:project`.

## A12 SOLIDWORKS writer research

### A12b: vendor-authored blind boss admission

The Codex SOLIDWORKS encoder worker owns this active task on `codex/solidworks-vendor-boss-admission`.
[PR #300](https://github.com/TryUniCAD/Kit/pull/300) delivers the research evidence and a safe manifest for exact private replay.
The task depends on A04, A06, A08, A12a, A14, and [PR #297](https://github.com/TryUniCAD/Kit/pull/297).
[PR #121](https://github.com/TryUniCAD/Kit/pull/121) retains property-reader ownership at `c0a401a607`.
[PR #288](https://github.com/TryUniCAD/Kit/pull/288) retains ownership of catalogue capture supervision.
The scope is ordinary version-19000 parts with one supported straight-line loop and a driving blind boss.
Whole-source admission requires complete feature, manager, partition, and presentation semantics in archive-free JSON.
Generation, independent held-out native verification, and the exact SDK publication evidence remain open.

### A12b-P03ConstraintIntent

The [native P03 SOLIDWORKS witness](https://github.com/TryUniCAD/Kit/pull/338) at `1158fff0ed` passed seven licensed stages in 95.524 seconds. It covers the generated sample and a depth edit with separate reopen. The original source history and public writer admission remain open.

| Child                        | Scope and owner                                                                                                                                                 | Dependencies                                                                                                                                                                                                                  | Delivery and exit                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| ---------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A12b-P03ConstraintIntent     | Shared encoder worker. Project one source-bound positive XY P03 SOLIDWORKS rectangle and first blind Boss into the existing research logical constructor input. | A04c saved relations, A06d source-bound owner evidence, the catalogue logical Boss input on main and existing generative archive work. Coordinate with PR #121 and A12b exact SI, plane and depth owners.                     | [PR #314](https://github.com/TryUniCAD/Kit/pull/314) from `codex/p03-constrained-boss-intent`. Require deterministic source JSON replay, ordered native operands, distinct Origin, loop point aliases and owner/span checks. Reject changed evidence without publishing output. Native generation, editable measurement and public writer admission stay open.                                                                                                                                                                                                                                                                           |
| A12b-P03ConstrainedCandidate | Shared encoder worker. Bind proved implicit body ownership and source relation evidence to a source-free constructor request for the one positive P03 baseline. | PR #314 source proof and the authored logical Boss constructor on main. The SOLIDWORKS owner retains public writer and licensed measurements.                                                                                 | [PR #325](https://github.com/TryUniCAD/Kit/pull/325) from `codex/p03-constrained-boss-candidate`. Require atomic request custody, exact fresh-process generation from that request and explicit target settings, and strict target graph and body readback. Record source Join separately from target first-body Create. Native merge/edit behavior, held-out generalization and public publication remain open.                                                                                                                                                                                                                         |
| A12b-P03SdkReadback          | Shared encoder worker. Compare the exact generated P03 native archive with its pinned saved source at the independent public SDK reader boundary.               | [PR #325](https://github.com/TryUniCAD/Kit/pull/325) generated bytes and [PR #121](https://github.com/TryUniCAD/Kit/pull/121) reader at `c0a401a607`. The SOLIDWORKS owner retains native measurement and derived-state code. | [PR #328](https://github.com/TryUniCAD/Kit/pull/328) from `codex/p03-independent-sdk-readback`. Require fresh default strict reads and separate supported option results, exact input hashes, ordered sketch operands and Origin references, driving dimension owners, full unresolved remainder and the first actual semantic mismatch or refusal. The [pinned readback](../../Changes/Research/Encoder/ConstrainedBoss/ConstrainedBossSdkReadback.md) recorded default strict refusal, design-only graph differences, keyword order and the full unresolved inventory. Licensed qualification and public writer admission remain open. |

Related deliveries preserve narrower boundaries. The [absolute depth units fix](https://github.com/TryUniCAD/Kit/pull/306) applies millimetre edits to already qualified authored requests. The [document plane visibility research](https://github.com/TryUniCAD/Kit/pull/308), [exact depth intent](https://github.com/TryUniCAD/Kit/pull/309) and [native plane witness](https://github.com/TryUniCAD/Kit/pull/310) remain separate. The plane witness measured the generated pair and On-state edit/save/reopen on the exact build in seven normal lifetimes, in 87.994 seconds. PR #310 has passing current-head CI and configured review on `95e76f0a4b`. Held-out plane coverage, visibility overrides, complete vendor-source state, public admission and merge-queue acceptance stay open. The [native exact-depth witness](https://github.com/TryUniCAD/Kit/pull/311) preserved the original D1 bits through an unchanged save and reopen in a nine-lifetime qualified batch. The [exact SI sketch intent research](https://github.com/TryUniCAD/Kit/pull/312) replays exact coordinates from prepared JSON. It still needs independent held-out and native acceptance. The [Fusion source-free cuboid candidate research](https://github.com/TryUniCAD/Kit/pull/307) remains a separate A11 delivery. Its bounded held-out candidate completed four guarded native stages. The [saved snapshot ownership fix](https://github.com/TryUniCAD/Kit/pull/313) refuses nine corruptions and preserves the existing constructor route. Two saved zero-address contrasts each passed seven native stages. Independently generated snapshots, complete vendor-source state and native qualification of that writer remain open. The [native exact-coordinate witness](https://github.com/TryUniCAD/Kit/pull/315) measures the generated SI sketch. The [combined authored intent research](https://github.com/TryUniCAD/Kit/pull/316) composes exact SI geometry and depth, Top annotation, construction planes and the supported Default configuration. Full vendor-source state and licensed combined acceptance remain separate. The [document precision research](https://github.com/TryUniCAD/Kit/pull/317) generates two and four decimal places across 16 MMGS rows with exact offline geometry preservation. Native acceptance of the new precision, other formatting and density or analysis defaults remain open.

Recent independent writer evidence remains separately owned. The [Fusion snapshot generator](https://github.com/TryUniCAD/Kit/pull/318) generates snapshot geometry and ownership links from a fixed-cuboid request. Full saved-source writing remains open. The [combined SOLIDWORKS native witness](https://github.com/TryUniCAD/Kit/pull/319) records twelve healthy lifetimes across geometry and supported presentation. The [document precision native witness](https://github.com/TryUniCAD/Kit/pull/320) records four fresh controlled lifetimes. The [resaved renderer diagnostic](https://github.com/TryUniCAD/Kit/pull/321) identifies the appearance-allocator disagreement and preserves the strict reader refusals. The [generated appearance witness](https://github.com/TryUniCAD/Kit/pull/323) binds two appearance scalars through fresh Definition generation and independent readback. The [empty cut-list property owner](https://github.com/TryUniCAD/Kit/pull/324) binds a Boolean intent to a fresh typed property substream, with exact standalone comparisons. The [Fusion saved parameter handoff](https://github.com/TryUniCAD/Kit/pull/326) retains named bindings and expressions from both observed allocation families through source-free generation. The [Fusion saved camera roles](https://github.com/TryUniCAD/Kit/pull/327) records exact source-free named camera generation and retained limits. Native application verification remains open. The [P03 keyword-order fix](https://github.com/TryUniCAD/Kit/pull/330) corrects the strict design projection while retaining the other 31 members. The [Fusion empty configuration envelope](https://github.com/TryUniCAD/Kit/pull/331) preserves both empty member orders and explicit absence. The [SOLIDWORKS empty-owner composition](https://github.com/TryUniCAD/Kit/pull/332) combines the typed empty property and appearance scopes in one generated part. Whole-source, native appearance and public conversion qualification remain open.

### Existing A12 evidence

The [caller-supplied rectangular Boss candidate](../../Changes/Research/Writers/SolidWorks/Metadata/SolidWorksPortableBossCandidate.md) accepts a validated neutral document and explicit typed target state for the bounded Front/Right, signed blind-extrusion scope.
It refuses unsupported required state and independently reads the complete generated archive before optional no-replace publication.
Two independent source reviews of `02d32d220eae0809988f1f52c442903a58a3de6b` found no actionable defects; this does not replace hosted execution, licensed acceptance or public writer qualification.

The [generation-19000 writer research](../../Changes/Research/Writers/SolidWorksWriterResearch.md) records evidence for the P03 rectangular blind boss, including the configuration-to-feature join, model header, and Definition notebook, appearance manager and terminal fields.
The [typed Definition constructor](../../Changes/Research/Writers/SolidWorksDefinitionStream.md) reproduced the complete stream in all 25 pinned saves at `2fc4acbd`. The [CMgr visual properties analysis](../../../re/solidworks/WriterResearch/CmgrVisual.md) reproduced the measured 300-byte DSPBR record on the same hosted run. The [blind boss display analysis](../../../re/solidworks/WriterResearch/DisplayStyle.md) reproduced the 94-byte style in eight P03 saves. The subsequent 284 bytes passed the archive gate at `f0962377`. [Hosted archive results for f0962377](https://github.com/TryUniCAD/Kit/actions/runs/43847585169/job/133231531685)
The hosted archive step at `af78da00` verified the [empty configuration mass record](../../Changes/Research/Writers/SolidWorksEmptyCmgrMass.md) across six P01 saves and the [blind boss handle and distance codecs](../../Changes/Research/Writers/SolidWorksBlindDistanceVerification.md) across eight P03 saves. [Hosted archive results for af78da00](https://github.com/TryUniCAD/Kit/actions/runs/43854211290/job/133254196499)
The [configuration manager part return](../../Changes/Research/Writers/SolidWorksCmgrPartReturn.md) reached both active-part object aliases in all 25 receipt-pinned saves. The hosted constructor comparison passed at `408f6ba3`. [Hosted archive step](https://github.com/TryUniCAD/Kit/actions/runs/43858305980/job/133268369127)
The [populated mass replay](../../Changes/Research/Writers/SolidWorksBossCmgrMass.md) matched the twelve physical fields across all eight P03 saves within declared tolerances. The [configuration atom link replay](../../Changes/Research/Writers/SolidWorksCmgrAtomLinks.md) reached the same typed allocations across six P01 and eight P03 saves. The constructor checks passed in the hosted archive step at `33c3f56d`. [Hosted archive step](https://github.com/TryUniCAD/Kit/actions/runs/43862799425/job/133283627698)
The [configuration manager external file](../../Changes/Research/Writers/SolidWorksCmgrExternalFile.md) carries the part allocator into the terminal lists for both path forms across 25 pinned saves. The [base return and aliases](../../Changes/Research/Writers/SolidWorksCmgrReturns.md) and [manager opening and inherited feature](../../Changes/Research/Writers/SolidWorksCmgrOpening.md) preserve both P01/P03 histories in all 14 saves. The hosted archive step passed these comparisons and the [blind-boss display placement](../../Changes/Research/Writers/SolidWorksBlindDisplayTail.md) at `f832a3b8`. [Hosted archive step](https://github.com/TryUniCAD/Kit/actions/runs/43865736099/job/133293681800)
The [ModelHeader revision constructor](../../Changes/Research/Writers/SolidWorksModelHeaderLogs.md), individual [CMgr visual](../../Changes/Research/Writers/SolidWorksCmgrVisualPrefix.md), [base header](../../Changes/Research/Writers/SolidWorksCmgrBaseState.md) and [base collection](../../Changes/Research/Writers/SolidWorksCmgrCollections.md) records, and the [blind-boss display cache](../../Changes/Research/Writers/SolidWorksBlindDisplayCache.md) passed the hosted archive gate at `ce413404`. [Hosted archive step](https://github.com/TryUniCAD/Kit/actions/runs/43869234190/job/133305694339)
The [complete ModelHeader constructor](../../Changes/Research/Writers/SolidWorks/SolidWorksModelHeaderTail.md) checked the document stamps and independently measured bounds across 25 saves. The [complete CMgr constructor](../../Changes/Research/Writers/SolidWorks/SolidWorksCmgrComposition.md) matched all six sketch-only P01 streams exactly. The eight P03 streams matched outside the twelve geometry-derived mass values, with all twelve within their declared tolerances. Both full-stream comparisons passed the hosted archive gate at `d4e2baa8`. [Hosted archive step](https://github.com/TryUniCAD/Kit/actions/runs/43873906447/job/133321858013)
The [named Config-0 root](../../Changes/Research/Writers/SolidWorks/SolidWorksConfigurationRoot.md), its [visual body](../../Changes/Research/Writers/SolidWorks/SolidWorksConfigurationVisual.md), the [favorite handle and distance return](../../Changes/Research/Writers/SolidWorks/SolidWorksBlindDisplayFavorite.md) and the [base display fields](../../Changes/Research/Writers/SolidWorks/SolidWorksBlindDisplayBase.md) passed the hosted archive gate at `d4e2baa8`. The [inactive selector](../../Changes/Research/Writers/Display/SolidWorksInactiveBossSelector.md) adds a guarded zero in the last four-byte field. The licensed one-field candidate preserved the boss measurements and exited normally. The independent stock control failed during exit, so the watchdog campaign remains unaccepted. [Hosted archive step](https://github.com/TryUniCAD/Kit/actions/runs/43873906447/job/133321858013)

The [paired archive gate](https://github.com/TryUniCAD/Kit/actions/runs/43878525516/job/133337869438) passed at `3cdcaca6` with the resolved system folders, annotation cabinet, unit table and configuration view checks. Subsequent read-only evidence fixes the boundaries for the [body and material folders](../../Changes/Research/Writers/SolidWorks/SolidWorksResolvedFolderTail.md), [model settings and hatch](../../Changes/Research/Writers/SolidWorks/SolidWorksConfigurationModelBody.md), [configuration and resolved archive framing](../../Changes/Research/Writers/SolidWorks/SolidWorksConfigResolvedArchive.md) and [complete blind-boss display](../../Changes/Research/Writers/Display/SolidWorksBlindBossDisplay.md). Hosted reconstruction and complete native part acceptance require their own observations.

At `ce538c42` the hosted archive check and its bound receipt passed with the complete first configuration split, the resolved folders through the environment and material, and the blind-boss display and start specification. The [principal planes](../../Changes/Research/Writers/SolidWorks/SolidWorksResolvedPrincipalPlanes.md) and [Origin](../../Changes/Research/Writers/SolidWorks/SolidWorksResolvedOrigin.md) extend the resolved writer through the first authored profile boundary. Full part acceptance remains open. [Hosted archive step](https://github.com/TryUniCAD/Kit/actions/runs/43883397404/job/133354975112)

The hosted archive receipt at `0a70ff7e` covers the [framed resolved opening](../../Changes/Research/Writers/SolidWorks/SolidWorksOrdinaryResolvedOpening.md) through the first authored point count. The [standard Config-0 view writer](../../Changes/Research/Writers/SolidWorks/SolidWorksConfigSavedViews.md) computes the ten camera bases and handles their native class and object slots. Its read-only evidence covers all 14 P01 and P03 saves up to the sketch-block manager. [Hosted archive step](https://github.com/TryUniCAD/Kit/actions/runs/43890240800/job/133379363468)

The [licensed P03 omission witness](../../Changes/Research/Writers/SolidWorks/SolidWorksArchiveOmissions.md) opened a repack without the physical partition, ghost partition, lightweight data or display list streams. A depth edit and restore preserved the expected volume and center of mass, and the stock controls exited normally. A synthesized P03 candidate can use this evidenced member set. The P01 omission witness and full generated native acceptance remain open.
The [first six resolved system folders](../../Changes/Research/Writers/SolidWorks/SolidWorksResolvedFolders.md) and the [annotation cabinet](../../Changes/Research/Writers/SolidWorks/SolidWorksResolvedCabinet.md) join the licensed tree names and header IDs in all 14 saves. Together they allocate 26 slots and preserve the cabinet's reciprocal Notes references. The [Config-0 units table](../../Changes/Research/Writers/SolidWorks/SolidWorksConfigurationUnits.md) and [model presentation fields](../../Changes/Research/Writers/SolidWorks/SolidWorksConfigurationModelView.md) preserve unit ownership, optional curvature state and reference-plane presentation.
The [configuration storage index](../../Changes/Research/Writers/SolidWorks/SolidWorksPartConfigurationIndex.md) reconstructs the active-config stream. The [archive framing](../../Changes/Research/Writers/SolidWorks/SolidWorksPartArchiveFraming.md) derives the paired ZIP timestamps and supplies typed generation-19000 storage entries. The [native Student-context Boss witness](../../Changes/Research/Writers/SolidWorks/Metadata/NativeStudentBossWitness.md) records the licensed opening and editable lifecycle of one independently assembled part.
The saved controls support offline format research while A06 graph qualification and A09 codec evidence remain open.
A12 still needs complete native generation from a qualified portable graph, refusal at the writer boundary, and controlled application evidence for that public route.
The separate SOLIDWORKS generative research in PR #121 records controlled load, edit, rebuild and fresh-reopen evidence for radius and diameter sketches and bounded blind circle bosses on build 34.5.2.0604. That source supplies independent constructor and oracle evidence for A12 and A16. The current public writer and qualified routes on PR #94 remain open. [PR #121 source and scope](https://github.com/TryUniCAD/Kit/pull/121)

## A16 FreeCAD end-owner bindings

| Child ID | Deliverable                                                 | Owner      | Status   | Remaining evidence                                                                                                                                                                                                                                      |
| -------- | ----------------------------------------------------------- | ---------- | -------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A16a     | Explicit forward and reverse FreeCAD extrusion dependencies | jdharcourt | checking | The [native emission repair](../../Changes/Freecad/FreeCadTwoLengthBindings.md) preserves ordered end owners and physical units; an exact `abfba60a` operator replay reported correct links, with native acceptance still required                      |
| A16b     | Native FreeCAD symmetry and reversal preservation           | jdharcourt | checking | The [native reader repair](../../Changes/Freecad/FreeCadNativeEndSemantics.md) reads saved flags independently of distances; native-only public process and native acceptance evidence remain required                                                  |
| A16c     | Independent FreeCAD direction and reversal emission         | jdharcourt | checking | The [inline writer repair](../../Changes/Freecad/FreeCadReversedExtrusion.md) emits the normalized base direction and native reversal flag independently; hosted public-write process and native acceptance evidence remain required                    |
| A16d     | Calculated initial FreeCAD extrusion geometry               | jdharcourt | checking | The [initial-shape implementation](../../Changes/Freecad/FreeCadInitialExtrusionShapes.md) calculates an owned cache for the scoped inline profile family; hosted process checks and independent initial-open evidence before recompute remain required |
| A16e     | Honest fresh FreeCAD extrusion acceptance flags             | jdharcourt | checking | The [attestation repair](../../Changes/Freecad/FreeCadInitialGeometryAttestation.md) keeps fresh unqualified extrusion output explicitly incomplete and strict destinations protected; hosted process checks remain required                            |
| A16f     | Refusal of changed inline FreeCAD snapshots                 | jdharcourt | checking | The [inline manifest guard](../../Changes/Freecad/FreeCadInlineManifestGuard.md) checks scoped native controls before returning a snapshot; hosted process coverage, saved native edit controls and full edit reconstruction remain required            |
| A16g     | Native FreeCAD spreadsheet alias dependencies               | jdharcourt | checking | The [alias recovery](../../Changes/Freecad/FreeCadNativeSheetAliases.md) requires unique actual cells, raw saved numeric evidence and quantity corroboration; hosted read/replay process coverage remains required                                      |

The [earlier readiness observation](../../Changes/Research/Readers/Comparison/FreeCadTwoLengthReadiness.md) records the missing reverse link and equal-length roster crossing on its original checkpoint.
The repair does not admit unsupported linked definitions or fallback carriers.
The [installed FreeCAD 1.1.4 witness](../../Changes/Freecad/FreeCadEndNativeWitness.md) records scoped end-driver edits, restoration, save and fresh reopen at `b32222b5`; original packages required native recompute before exposing solids, so initial geometry availability and broader qualification remain unresolved.
Calculated cache presence does not qualify the route or establish the initial-open result.
The [later calculated-cache witness](../../Changes/Freecad/FreeCadInitialOpenWitness.md) at `161885d8` closes the pre-recompute initial-open measurement for three rectangular controls and records independent edits, restoration, save and fresh reopen.
It retains false research flags and leaves the other cache families and route qualification unfinished.
The PR #158 [rectangle verification](../../Changes/Freecad/FreeCadRectangleVerification.md) records a fresh FreeCAD 1.1.4 witness for three rectangular controls, plus supplemental saved-edit and spreadsheet alias cases. The [exact replay repair](../../Changes/Freecad/FreeCadExactReplayOrdering.md) preserves admitted source bytes while retaining the strict usability flags and fresh-output checks. The broader A16 checking and qualification requirements remain open.
The next independent native witness must measure the original package immediately after open and before explicit recompute, then repeat driving edits, restoration, rebuild, save and fresh reopen with healthy controls.
A13, A15 and the remaining route-specific acceptance requirements stay open.
The inline guard and alias recovery are separate reader repairs, not native qualification.
Unsupported edited graph reconstruction, cached BREP freshness and native body inventory remain separate work.

## Parallel-session child steps

These rows incorporate the [parallel-session design](ParallelSessions.md#delivery).
Their parent identifiers remain stable.
They are not implemented by documenting the rows.

| Child ID | Deliverable                                                                          | Depends on                                           | Owner      | Status   | Exit criterion                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                           |
| -------- | ------------------------------------------------------------------------------------ | ---------------------------------------------------- | ---------- | -------- | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A08a     | Supervisor, private session directories, pools, controller interface and A03 adapter | A03 technical substeps                               | Stephen316 | complete | Six supervisor process scenarios passed at `c1c3fcce`, alongside fifteen controller scenarios covering counted resources and pool claims                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                 |
| A08b     | Headroom, adaptive limits, calibration and grouped small-file sessions               | A08a                                                 | jdharcourt | complete | Capacity accounting, adaptive growth and all three reductions, grouped execution and standalone calibration verified. The [Linux reserve witness](../../Changes/Research/Supervisor/AmbientMemoryReserve.md) passed at `5605c58f`. The [matched Windows sweep](../../Changes/Research/Supervisor/SixteenWorkerCalibration.md#windows-sweep-with-the-warm-claim-helper) verified five concurrency levels and clean teardown                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| A08c     | Isolated application authoring, trace and acceptance workers                         | A02b, A08a                                           | jdharcourt | active   | The supervisor recovered acknowledgement of a [licensed P04 readback](../../Changes/Research/Workers/SolidWorksQueuedReadback.md#licensed-job-evidence). The [Fusion queue](../../Changes/Research/Workers/FusionPhaseQueue.md) bounds the restart wait and retains timeout request custody. The [owner archive command](../../Changes/Research/Workers/FusionPhaseAudit.md) preserves a proven unclaimed Phase A probe and releases that probe's quarantine, with archive and refusal cases verified on macOS at `f15b9cea`. The phase audit verified its archived receipt at `32ccaf06`. The owner command can queue one exact archived retry after validating the manifest, parked attempt, retry budget and resource ownership. The [macOS run](https://github.com/TryUniCAD/Kit/actions/runs/43723299668/job/132839798075) verified the Phase A parking repair and both Phase B restart cases. Licensed Fusion dispatch, automatic CAD restart and the unattended pilot remain open |
| A08d     | Installed CLI compatibility, delivered separately in PR #119                         | A03, A04a, A05a, A08a source interfaces              | jdharcourt | complete | PR #119 merged as `249cf7dc`. The installed CLI verified an independent research checkout of PR #94 tested merge `e60486e0`. Linux passed 27 cases with one Windows-only skip. Windows passed 17 cases.                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                  |
| A08e     | Windows host support for the supervisor and application workers                      | A08a                                                 | jdharcourt | active   | The [licensed Windows queue](../../Changes/Research/Workers/SolidWorksQueuedReadback.md) accepted 25 fresh SOLIDWORKS observations across P01, P03 and P04. Licensed [timeout rearm](../../Changes/Research/Workers/SolidWorks/TimeoutRearm.md#licensed-two-attempt-witness) and [restart replay](../../Changes/Research/Workers/SolidWorks/TimeoutRearmReplay.md#licensed-restart-witness) verified archival, a second native dispatch and the configured attempt limit for P04. Native Fusion execution remains open                                                                                                                                                                                                                                                                                                                                                                                                                                                                   |
| A10a     | Optional Codex runner and private data boundary                                      | A08a, A07, A09; explicit model-command authorization | Unassigned | planned  | Candidate validation, isolated reads, bounded packets/patch paths and verified runner contracts                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |
| A10b     | Step validation, selector, failure log and start-step routing                        | A10a                                                 | Unassigned | planned  | Separate infrastructure/model failures, exact cache keys, stable packet prefixes, budgets, fallback after a first-step failure and two-failure start-step routing                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| A10c     | Use report for each model step and route key                                         | A10b, A09                                            | Unassigned | planned  | Recorded attempts, passes, model failures and tokens per pass for each step. The report never changes the selected models                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                |
| A10d     | Optional Claude API and Claude Code runners                                          | A08a, A07, A09; applicable authorization             | Unassigned | planned  | Provider validation, serving-model attribution, bounded errors and private-data/policy gates                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                             |
| A14a     | Controller and corpus process gates                                                  | A03 technical substeps                               | jdharcourt | complete | Seven corpus and fifteen controller scenarios passed at `22a59e68`; extend the gate when interfaces change                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| A14b     | Reader, comparator and writer regression gates                                       | A04a, A05; A06 for paired gates                      | jdharcourt | active   | Pinned reader/outcome and native-field refusal gates passed at `22a59e68`. The nine [discovery archive reports](../../Changes/Research/DiscoveryArchiveGate.md) and 45 public Fusion reader cases passed in the [hosted archive step](https://github.com/TryUniCAD/Kit/actions/runs/43730082272/job/132860400807) at `f15b9cea`. Paired comparator and writer acceptance still require A06 and independent native evidence                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                               |
| A14c     | Batched remote verification receipts                                                 | A03, A09, A14b                                       | jdharcourt | blocked  | The [paired discovery runner](../../Changes/Research/Controller/PairedDiscoveryReplay.md) settled 25 archive pairs in `waiting_ci`. The [paired CI release](../../Changes/Research/Controller/PairedCiBatchRelease.md) and [candidate selector](../../Changes/Research/Controller/PendingCandidateDependencies.md) preserve the exact attempts and provisional dependencies. Further work waits for A09 and A14b completion. Live successful release and per-member failure isolation remain open                                                                                                                                                                                                                                                                                                                                                                                                                                                                                        |
| A15a     | Two-week deterministic operating pilot, with optional enabled model pools            | A07, A08b, A14; A10c/A10d only when enabled          | Unassigned | planned  | Measure elapsed and active agent time, throughput, recovery, blockers, verified capability gains, and any operator intervention. Track model spend when enabled                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                                          |

The model pairs do not become runtime requirements for a models-off pilot.
The coordinating agent runs remote CI in batches. See [batched remote verification](AutomationPlan.md#batched-remote-verification).
A08c includes the [always-busy application loop](ParallelSessions.md#application-workers-that-stay-busy): continuous claims, work ahead of decoding, scheduled resets and batch controls.
A08e targets the controller, supervisor and both applications running on one Windows host. The queued SOLIDWORKS P04 readback has run on that host. Native Fusion execution remains open.
The local-check proposal is not in force: all test execution remains remote.
A10 must not silently approve model-run shell commands or transmit private designs.

## Required PR progress comments

Post a top-level comment on [PR #94](https://github.com/TryUniCAD/Kit/pull/94) when claiming authorized work.
Post whenever any change or stage starts, progresses meaningfully, completes, becomes blocked or is handed off.
Post after every accepted push and failed verification.
A chat update or PR-body edit does not replace a top-level comment.
During sustained work, post at least one consolidated update per working day.
Do not post repetitive polling messages.
Implementation step IDs must appear in PR descriptions, relevant commits and progress comments.
All implementation stays on PR #94 and identifies the matching register rows.
Do not open separate PRs for A01–A16 unless the user changes this instruction.

Use a short, readable Markdown comment with these sections.
Replace every bracketed value and link evidence directly.

```markdown
### Current step: Axx — [step name]

**Status:** [active / blocked / checking / complete]
**Owner:** [github login]
**Revision:** [exact SHA or explicitly uncommitted]
**Work:** [branch and PR link]

**Completed**

- [Concrete result since the last update]

**Evidence**

- [Source/report link and exact-revision CI result]

**Remaining**

- [Unfinished exit criteria, or none for this step]

**Blockers:** [Missing prerequisite or none]
**Next:** [Specific next action or handoff]
```

For a claim, identify dependencies and the files the contributor owns.
For a blocker, state what change would make the job runnable.
For completion, link every required observation and identify the validated capability scope.
Do not use same-format success to close a cross-format conversion step.

## Documentation checkpoint

The current change aligns the plan, adds this register and records contributor instructions.
A01 now supplies the audited neutral-format decision and capability boundaries.
PR #94 now includes A02 corpus tooling, specifications and remote process coverage.
A03 and its heartbeat repair passed remote process verification at the recorded code checkpoints; PR readiness remains separate.
A04 adds a research reader boundary and evidence receipt around the existing codec.
No comparator, schema extension or application worker is established by that integration.
Native capture qualification remains blocked separately.
A04a–A04b passed remote verification. A04c has independent SOLIDWORKS measurements for bounded discovery comparisons.
At PR head `1bdb6743`, the remote discovery checks decoded all 25 parts. They verified six P01 edge counts and five XY endpoint comparisons, eight P03 boss direction cases, both P03 Front Plane directional Z bounds, both P04 equation bindings in eleven captures, and the resolved inch-length checks. The two expected Z intervals came from the independently measured boss centroids and depths. P01 and P03 YZ variants still fall back to the Front plane. [Discovery checks](https://github.com/TryUniCAD/Kit/actions/runs/43652490420/job/132623817084)
The P04 configuration-stream investigation links both sketches to resolved feature records in all eleven discovery captures. Licensed baseline A and YZ traces confirm both exact sketch boundaries and show that each profile reads the same live object from the shared map. The production reader still needs the corresponding versioned walk and a decode of the supporting face occurrence. The independent readback verifies the persistent boss face and both sketch transforms in all eleven. [Licensed archive trace](../../../re/solidworks/records/P04SketchResidence.md#licensed-sketch-boundaries-and-resolved-references), [native readback](../../Changes/Research/Workers/SolidWorksCutFaceReadback.md)
At `cdf53e1f`, the discovery reader agreed with all eleven measured native cut terminations. Ten blind cuts had matching neutral depths, including the 5 mm edit. The through-all cut preserved native code 1 and a missing authored depth. Its neutral definition was a native fallback.
At `dd9dfa9b`, the 25-file local discovery census verified the [typed through-all projection](../../Changes/Research/Readers/SolidWorksThroughAllProjection.md) with no authored length. The change leaves native reconstruction subject to the existing writer gates.
At PR head `5605c58f` and tested merge `c4f34448`, the hosted census matched all 1,136 comparisons across the 25 discovery files. The archive step passed the P04 through-all Parasolid re-export and independent area checks for both holed caps. The [P04 partition identity audit](../../Changes/Research/Workers/SolidWorks/DiscoveryPartitionIdentity.md) also joined the sole saved body to its typed resolved identity in eleven independently measured captures. Licensed editable acceptance remains open. [Hosted discovery and archive checks](https://github.com/TryUniCAD/Kit/actions/runs/43794606581/job/133060521405)
Later deterministic child steps remain available when their prerequisites pass.

### Reconciled remote evidence and current limits

The latest verified source checkpoint is PR head `22a59e68c839354f3e6672eec6f67aa647aa1dce` against main `d85e42479bccc79bea5e0c7eeca6a0411cc9e2a9`.
The Linux job tested GitHub merge revision `6267defee23cfaee79c68d79a5fffb46c1c00253` for those inputs.
Every PR CI report, including [CI Agg](https://github.com/TryUniCAD/Kit/actions/runs/43678423564/job/132703569338), passed at that checkpoint.
Subsequent documentation heads require their own CI; this records a verified source checkpoint rather than predicting their results.

| Gate                             | Actual result                                                              | Evidence                                                                                  |
| -------------------------------- | -------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| Linux CI contracts               | 136 passed, 19.26 seconds                                                  | [Linux job](https://github.com/TryUniCAD/Kit/actions/runs/43678423785/job/132703622509)   |
| Native/API/registry              | 327 passed, 159 existing unavailable-corpus/platform skips, 74.46 seconds  | Same Linux job                                                                            |
| Typed carrier boundaries         | 31 passed, 148.54 seconds                                                  | Same Linux job                                                                            |
| Corpus/preparation               | 7 passed, 12.14 seconds                                                    | Same Linux job                                                                            |
| SOLIDWORKS reader                | 3 passed, 44.24 seconds; 58 decoded, zero rejected                         | Same Linux job                                                                            |
| Output/application transport     | 17 passed, 35.38 seconds                                                   | Same Linux job                                                                            |
| Fusion reader                    | 5 passed, 50.64 seconds; exact 714-file baseline unchanged                 | Same Linux job                                                                            |
| Durable controller               | 15 passed, 67.21 seconds                                                   | Same Linux job                                                                            |
| Linux supervisor                 | 57 passed, 393.51 seconds                                                  | Same Linux job                                                                            |
| macOS worker processes           | 74 passed, 514.07 seconds                                                  | [macOS job](https://github.com/TryUniCAD/Kit/actions/runs/43678423785/job/132703622604)   |
| Windows worker processes         | 22 passed, 77.49 seconds                                                   | [Windows job](https://github.com/TryUniCAD/Kit/actions/runs/43678423785/job/132703622723) |
| Fusion archive/API compatibility | 2,960 passed, 3 existing unavailable drawing-example skips, 515.95 seconds | [Fusion job](https://github.com/TryUniCAD/Kit/actions/runs/43678423837/job/132703567976)  |

A05b compares every file against the original complete report pinned at `480d9d3a`.
The outcomes remain 12 strict, 685 partial and 17 rejected; aggregate agreement alone cannot pass that gate.
These results verify reader integration and outcome stability, not geometry, constraints, dependency semantics or native conversion.

A08b now has passing process evidence for [bounded logs and cleanup](../../Changes/Research/Supervisor/BoundedSessionLogs.md), [version-scoped memory estimates](../../Changes/Research/Supervisor/VersionedMemoryEstimates.md), [adaptive limits](../../Changes/Research/Supervisor/AdaptivePoolLimits.md), [grouped sessions](../../Changes/Research/Supervisor/GroupedSmallFileSessions.md), [owner-epoch fencing](../../Changes/Research/Workers/SupervisorOwnerEpoch.md), [POSIX launch gating](../../Changes/Research/Supervisor/PosixWorkerLaunchGate.md) and [offline calibration](../../Changes/Research/Supervisor/OfflineDecoderCalibration.md).
The Linux log explicitly records a measured healthy-minute increase to two sessions and deadline-pair backoff from two to one.
Both POSIX selections include all fourteen calibration cases; no saturated throughput recommendation is established.
The earlier Windows calibration completed 100 decodes and fell short of the eight-worker overlap threshold. The subsequent 64-input sweep qualified all five levels, and the hosted cgroup trial verified kernel OOM backoff. [Matched Windows sweep](../../Changes/Research/Supervisor/SixteenWorkerCalibration.md#windows-sweep-with-the-warm-claim-helper), [kernel OOM witness](../../Changes/Research/Supervisor/HostedSupervisorOom.md)
The corrected `cdf53e1f` Windows and macOS research suites passed 29 and 74 cases respectively. [Windows run](https://github.com/TryUniCAD/Kit/actions/runs/43693322495/job/132748412625), [macOS run](https://github.com/TryUniCAD/Kit/actions/runs/43693322495/job/132748412270)

At `69b9b773`, Windows passed 42 research cases and macOS passed 90, including the recovery and dependency-input process cases. [Windows run](https://github.com/TryUniCAD/Kit/actions/runs/43701120684/job/132772337494), [macOS run](https://github.com/TryUniCAD/Kit/actions/runs/43701120684/job/132772337490)
At `fa7e92d8`, the Windows calibration passed. The claim-group restart fixture failed when its reader and replacement producer opened the same owner barrier pathname. The updated fixture publishes a separate immutable barrier per owner digest. At `b6ce2ec9`, all 55 Windows checks passed, including the updated fixture. [Earlier Windows research job](https://github.com/TryUniCAD/Kit/actions/runs/43725708342/job/132847061624), [passing Windows research job](https://github.com/TryUniCAD/Kit/actions/runs/43728415623/job/132855298282)
At `f15b9cea`, macOS passed 94 worker checks with one Linux-only skip, including the owner archive and its restart replay. Linux passed all 58 supervisor checks at `f15b9cea`. [macOS research job](https://github.com/TryUniCAD/Kit/actions/runs/43730082272/job/132860400795), [Linux research job](https://github.com/TryUniCAD/Kit/actions/runs/43730082272/job/132860400807)
At `8b65c015`, macOS again passed 94 worker checks with one Linux-only skip, including the archived Fusion retry. The Windows calibration sweep passed, while two ownership fixtures required restoration of the member-list interface. The follow-up restores that callable through a complete checked native list. [macOS retry](https://github.com/TryUniCAD/Kit/actions/runs/43733838789/job/132871965585), [Windows sweep and ownership cases](https://github.com/TryUniCAD/Kit/actions/runs/43733838789/job/132871965525)
At `3d683585`, hosted native archive and read/write checks passed. The pre-pilot activity report passed its process fixture on Linux, Windows and macOS. The Windows job passed 56 cases, macOS passed 95 with one Linux-only skip, and Linux passed all 58 supervisor checks. [Hosted workflow](https://github.com/TryUniCAD/Kit/actions/runs/43739105328)
At `62853433`, the Linux archive gate passed 162 cases, the native read/write gate passed 350 with 159 skips, and the supervisor passed 58. macOS passed 97 with one Linux-only skip, including the between-job restart and startup fence checks. Windows passed 61 and failed the single timeout-link case. Its rerun checks single cancellation publication and preserves the first attempt's terminal diagnosis. [Linux job](https://github.com/TryUniCAD/Kit/actions/runs/43743507082/job/132901634724), [macOS job](https://github.com/TryUniCAD/Kit/actions/runs/43743507082/job/132901634705), [Windows job](https://github.com/TryUniCAD/Kit/actions/runs/43743507082/job/132901634428)
At `a006c275`, Windows passed all 64 supervisor checks, including first-attempt timeout linkage and failure to publish cancellation. macOS passed 97 with one Linux-only skip. Linux passed 163 archive checks, 350 native read/write checks with 159 skips, and all 58 supervisor checks. [Hosted workflow](https://github.com/TryUniCAD/Kit/actions/runs/43745878592)
Legacy no-owner controller calls and custom adapters without the fence capability remain explicitly unfenced.

A08c's five [durable-output intake](../../Changes/Research/Workers/DurableWorkerOutputs.md) cases passed on all three platforms.
The twelve [application transport/publication](../../Changes/Research/Workers/LocalApplicationDispatch.md) cases passed Linux/macOS.
Windows passed both unsupported-application parking cases and all four [immutable-record](../../Changes/Research/Workers/WindowsImmutableRecords.md) cases.
The revised sharing case proves refusal through CRT and native APIs plus successful same-path operations after handle release; successful pytest capture did not retain individual numeric error values.
These fixtures did not call native CAD APIs.
Licensed Fusion execution, automatic Fusion startup and CAD restart, batch resets and unattended operation remain open.
Completed and abandoned application spools stay retained until owner verification of actual controller acceptance; the completed-spool bound is 32 files and 520 MiB, not an OS write quota.

A04c records [hashed principal support candidates](../../Changes/Research/PrincipalSupportEvidence.md) for 25 measured identifiers, including three YZ variants.
Licensed traces resolve the principal-plane class in four captures and locate the enclosing profile transform in both traced YZ rectangle profiles. The public reader binds the P01/P03 support records and the later typed P04 face support and constraints. [Licensed loader observations](../../../re/solidworks/records/PrincipalSupportCandidates.md#licensed-loader-observations), [P04 face support](../../Changes/Research/Readers/SolidWorks/SolidWorksCutFacePlacement.md)
The [native-field refusal](../../Changes/Research/Readers/NativeFieldWriteRefusal.md) and [writer qualification](../../Changes/Research/Readers/NativeSemanticWriteQualification.md) regressions passed, preserving required-semantic refusal and destinations through real public/direct boundaries.
The full Fusion run also verifies the corrected explicit/inferred writer-ordering cases.
None of those refusals supplies the missing positive native qualification.

A02d has fresh owned SOLIDWORKS sessions for the 25 discovery files. The queue recorded passing controls, an unchanged source roster, observed process exit and acknowledgement. The standalone licensed P02 run verified all five circle archives before and after rebuild with healthy controls, zero recorded open errors and warnings, and unchanged source hashes. [Licensed discovery readback](../../Changes/Research/Workers/SolidWorksQueuedReadback.md), [licensed P02 readback](../../Changes/Research/Workers/SolidWorks/CircleBindingReadback.md)
The Fusion owner reported a licensed P01–P04 two-process capture on build 2706.1.17, including the corrected P04 support and participant bindings. The owner reported the separately integrated intake at a local revision. The shared qualification gate still needs to admit both sources. Automatic Fusion queue dispatch retains its A08c requirement. [Fusion native result](https://github.com/TryUniCAD/Kit/pull/94#issuecomment-6917450974), [Fusion intake checkpoint](https://github.com/TryUniCAD/Kit/pull/94#issuecomment-6918533807)
P05 stays reserved for holdout. Zero native pairs are qualified.
The Fusion owner also reopened the four pinned A05c radial archive controls on build 2706.1.17. All eight before/after recompute observations found one outer circular loop, the same sketch-owned circle as the radial or diameter dimension's operand, the original driving/reference state and a closed full-turn runtime evaluator. The saved Design and ASM parameter intervals retain their own archive meanings. The scoped packaged strict reader now binds the verified radial parameter graph for the single-circle XY controls. It preserves both driving and reference roles and keeps native writer admission separate. [Licensed circular observations](https://github.com/TryUniCAD/Kit/pull/94#issuecomment-6921804904)

A06 waits for qualified A02d/A04c/A05c evidence. The [P01 and P03 archive comparison](../../Changes/Research/Readers/Comparison/RectangularPairEvidence.md) matches all fourteen principal perimeters, twenty-eight dimension sizes, and eight signed blind Boss displacements while preserving the tools' dimension and profile declarations. The [P04 archive comparison](../../Changes/Research/Readers/Comparison/ArchivedCutHistory.md) joins each Cut to its target and support on the earlier extrusion. All eleven pairs agree on the saved solid measurements, perimeter edges, Cut support plane, and compared extent fields. Fusion uses a midpoint with driving expressions, and SOLIDWORKS uses derived perimeter offsets. The hosted discovery gate includes blind versus through-all and an ambiguous edge control. The perimeter report now retains ambiguous alternatives with their endpoint distances. A07 paired rescans require the saved archive hash and format from the accepted report. Both changes passed local pinned archive replay at the [published checkpoint](https://github.com/TryUniCAD/Kit/pull/94#issuecomment-6919282530). A06/A07 qualification, A09 and both native writers retain their declared dependencies.
The [A11 origin-coincidence probe](../../Changes/Fusion/Authoring/FusionOriginCoincidenceProbe.md) generates a rectangle with a distinct sketch origin and verifies the archived constraint operands and observer slots against fourteen controls. The [sketch-owned dimension probe](../../Changes/Fusion/Authoring/FusionOwnedDimensionProbe.md) generates two direct driving parameters without global duplicates and compares their saved links with six P01 captures. The Fusion owner verified both fixed generated candidates on build 2706.1.17. Each candidate passed independent width and height edits, restoration and a separate fresh-process reopen. All eight controls passed. The native outputs retained a distinct corner-to-Origin coincidence, and the sketch-owned candidate retained exactly two owned drivers. This evidence covers the manual sketch-only probes. Queued native dispatch, source-derived target acceptance and the full A11 writer scope remain open. [Licensed Fusion witness](https://github.com/TryUniCAD/Kit/pull/94#issuecomment-6921349933)

The [A07 signed depth search](../../Changes/Research/Inference/FusionSignedDepthSearch.md) replayed all eight P03 Fusion saves. Signed little-endian float64 centimetres matched both typed locations. The [affected replay](../../Changes/Research/Inference/FusionDepthAffectedReplay.md) queued one A03 rescan when the signed hypothesis changed to magnitude-only. Seven save predictions stayed unchanged. Which copy controls rebuild remains open.

The [A09 two-pad discovery grid](../../Changes/Research/Writers/SolidWorksTwoPadDiscovery.md) contains five licensed SOLIDWORKS saves with independent rebuild and edit measurements. Both owned native processes exited with code zero. The upper sketch followed a base depth change from 10 to 11 mm and returned to its original support on restoration. A07 qualification, the complete typed archive map, donor-free generation and native acceptance of the generated part remain open.

The [A12 rectangle field synthesis](../../Changes/Research/Writers/SolidWorksRectangleFieldSynthesis.md) regenerated 114 field spans across six P01 saves. The [sketch style replay](../../Changes/Research/Writers/SolidWorksSketchStyleFields.md) generated 60 visual records and widths. The [part bookkeeping emitter](../../Changes/Research/Writers/SolidWorksPartBookkeeping.md) independently constructed and read back a metadata container. Reference allocation, the remaining configuration streams and complete native part generation remain open.

The [A04c licensed support replay](../../Changes/Research/Readers/SolidWorks/SolidWorksLicensedCutSupport.md) matched the saved support owner, plane and visible cap area to both native observation phases on all eleven P04 parts. The [licensed sketch replay](../../Changes/Research/Readers/SolidWorks/SolidWorksLicensedCutDimensions.md) matched 132 dimension values and roles, 44 centering equation assignments, 264 ordered dimension attachment slots and 330 sketch relations.

The [independent circular Boss discovery](../../Changes/Research/Readers/SolidWorks/SolidWorksRadialDiscovery.md) traces the typed primary circle, driving diameter and Origin coincidence against three licensed source archives. A separate [native edit witness](../../Changes/Research/Readers/SolidWorks/SolidWorksDrivingEdits.md) confirms independent diameter and depth edits, restoration and fresh reopen on those source copies. Radial display ownership, circular profile return and native conversion qualify separately.

The [A04c face producer census](../../Changes/Research/Readers/SolidWorks/SolidWorksCensusFaceProducer.md) reports `BlindBoss` for all eleven P04 cut supports. The [expanded timeline census](../../Changes/Research/Readers/SolidWorks/SolidWorksDiscoveryTimeline.md) matched 818 comparisons, including 25 active configurations and 66 ordered authored features, at hosted merge `41084574`. The [profile section census](../../Changes/Research/Readers/SolidWorks/SolidWorksDiscoveryProfileSections.md) matched the area and centroid of all 36 licensed sections at hosted merge `b008c6a8`. The [local body replay](../../Changes/Research/Readers/SolidWorks/SolidWorksDiscoveryBodyMeasurements.md) matched volume and centroid for all 19 measured solids at `68f73df3`.

The [A04c parameter replay](../../Changes/Research/Readers/SolidWorks/SolidWorksDiscoveryParameterRoles.md) matched 25 named rosters, 101 driving dimensions and 22 equation-derived dimensions at `ff9f38d7`. Hosted merge `7d662f29` reproduced all 1,076 comparison results across the 25 files. The [extrusion direction replay](../../Changes/Research/Readers/SolidWorks/SolidWorksDiscoveryOperationAxes.md) added 30 profile links and 30 signed directions at `32647c26`. Hosted merge `918a148d` reproduced all 1,136 matches. Explicit body-scope controls and held-out qualification remain open. [Expanded hosted census](https://github.com/TryUniCAD/Kit/actions/runs/43777157645/artifacts/14186622487)

The [A08b grouped settlement change](../../Changes/Research/Supervisor/GroupedAdaptiveSettlement.md) excludes a physical worker group from adaptive capacity decisions when the controller fences every member's completion. The [deadline-pair event](../../Changes/Research/Supervisor/AdaptiveDeadlineEvidence.md) records both accepted physical sessions and their elapsed interval. At `786736c55`, 59 hosted Linux supervisor cases passed. The observed deadline pair recorded two distinct sessions, about 0.206 seconds between their accepted stop observations, and a numeric reduction from two workers to one. [Hosted Linux supervisor evidence](https://github.com/TryUniCAD/Kit/actions/runs/43770822331/job/132986201011)

The [kernel OOM estimate](../../Changes/Research/Supervisor/KernelOomMemoryEstimate.md) doubles the persisted reservation floor for the affected kind, tool version and group size after one accepted, verified Linux kernel OOM. At hosted merge `b008c6a8`, the cgroup OOM increased the reservation from 64 to 128 MiB, the ordinary `SIGKILL` control stayed at 64 MiB, and both runs cleaned up successfully.

The [A08b capacity status](../../Changes/Research/Supervisor/LiveSupervisorCapacity.md) reports the running supervisor's last admission decision and per-kind reservations. It validates owner identity, configuration, pause generation and freshness before returning the observations. At `648ddf5c`, the live status checks passed in the 59-case Linux, 92-case Windows and 143-case macOS supervisor runs. [Hosted workflow](https://github.com/TryUniCAD/Kit/actions/runs/43774889237)

Codex owns the A08b Windows adaptive CPU follow-up on [PR #281](https://github.com/TryUniCAD/Kit/pull/281).
It depends on the existing supervisor resource measurements and keeps the configured CPU and memory reserves.
Exit requires a real Windows supervisor to observe a valid CPU interval and increase only when headroom and the existing interval permit it.
The 256-job Windows replay observed increases from nine to eleven with equal neutral digests and intact reserves.
[Windows adaptive CPU measurement](../../Changes/Research/Supervisor/Adaptive/WindowsAdaptiveCpu.md)

The [A08b controller capacity refusal](../../Changes/Research/Supervisor/ControllerCapacityRefusal.md) at `c4526025` reports a real A03 concurrency refusal alongside the locally calculated headroom. The two-pool case passed on Linux, Windows and macOS at `b9efdb5e`. The Windows job failed an independent SOLIDWORKS rearm case. The [sampled A03 capacity view](../../Changes/Research/Supervisor/ControllerCapacitySnapshot.md) at `863c157b` counts shared logical slots separately from physical worker sessions. Its grouped-plus-singleton process check passed on hosted Linux and macOS at `3cd136ad`. [Earlier workflow](https://github.com/TryUniCAD/Kit/actions/runs/43779565898), [capacity process results](https://github.com/TryUniCAD/Kit/actions/runs/43781577583)

The [A08b grouped offline calibration](../../Changes/Research/Supervisor/GroupedOfflineCalibration.md) accepted the same 64 pinned Fusion discovery archives once per arm and produced the same neutral output digest in two Windows runs at `50a4892b` and `ed0aa4bd`. The second run used 64 singleton sessions in 224.825 seconds and ten verified group sessions in 60.507 seconds. The grouped archive process case passed on hosted Linux and macOS at `f3e6b6cd`. Linux and macOS throughput remain unmeasured. [Hosted workflow](https://github.com/TryUniCAD/Kit/actions/runs/43777547783)

At PR head `5605c58f` and tested merge `c4f34448`, all 63 Linux supervisor cases and all 95 Windows supervisor cases passed. The [ambient reserve witness](../../Changes/Research/Supervisor/AmbientMemoryReserve.md) verified one limit reduction while both workers kept running and completed their first attempts. Linux separately verified healthy growth and the deadline-pair reduction. The kernel OOM artifact from the same merge records a limit decrease from two to one, an estimate increase from 64 to 128 MiB and verified cleanup. Its ordinary signal control held the limit and estimate. The separate macOS A08c two-pair acknowledgement case failed while waiting for the first replay marker. [Linux supervisor](https://github.com/TryUniCAD/Kit/actions/runs/43794606581/job/133060521405) · [Windows supervisor](https://github.com/TryUniCAD/Kit/actions/runs/43794606581/job/133060521425) · [Kernel OOM artifact](https://github.com/TryUniCAD/Kit/actions/runs/43794606581/artifacts/14193359201) · [macOS application failure](https://github.com/TryUniCAD/Kit/actions/runs/43794606581/job/133060521248)

The [A08e archive verifier](../../Changes/Research/Workers/SolidWorks/OfflineRearmEvidence.md) checked 94 retained objects across four licensed Windows runs after their listeners exited. The P04 run at `5770f1b3` also proved replacement-supervisor recovery from separately pinned event and spool records.

The [Windows owner fixture](../../Gotchas/Research/Workers/WindowsOwnerFixtureCollector.md) now uses an isolated Python collector to supply its exit code. At `47de6ad0`, the updated owner and rearm cases passed in the 91-case Windows job. [Hosted Windows evidence](https://github.com/TryUniCAD/Kit/actions/runs/43772995626/job/132992935662)

The [Windows process identity helper](../../Changes/Research/Workers/WindowsStdlibIdentity.md) reads the exact FILETIME through Python's standard library. Its isolated process case passed in the hosted run at `47de6ad0`. Windows Fusion Phase A also requires pinned peer helper loading, protected records and locks, and SID and desktop-session admission.

The [Windows record custody helper](../../Changes/Research/Workers/WindowsStdlibRecords.md) uses standard-library Win32 calls for protected reads and endpoint locks. All 92 hosted Windows supervisor cases passed at PR head `648ddf5c`, including the isolated protocol read and lock case and the live-capacity recovery case. [Hosted Windows evidence](https://github.com/TryUniCAD/Kit/actions/runs/43774889237/job/132998931881)

The [A08e Windows Fusion Phase A admission](../../Changes/Research/Workers/WindowsFusionPhaseA.md) at `a01f6e7f` requires owner opt-in, pinned startup bytes and live same-owner, same-session process identity. The hosted open-document refusal used the actual A03 store, add-in bootstrap and queue with a disposable document-state stub. It passed in the 93-case run at `f3e6b6cd`. A licensed Windows Fusion capture remains open. Windows Phase B and the two-body scope workflow stay parked. [Hosted Windows job](https://github.com/TryUniCAD/Kit/actions/runs/43777547783/job/133007249020)

At `b9efdb5e`, Windows passed 93 cases and failed the SOLIDWORKS P01/P03 rearm case after its first accepted rearm. The [rearm timing repair](../../Changes/Research/Workers/SolidWorks/TimeoutRearm.md) at `d5281135` coordinates native cleanup with the exact disposable client's exit and cancellation. The supervisor counts completed settlement as progress before evaluating idle shutdown. All three repaired rearm cases passed on tested merge `e1fa7f1d`. That job reported a collection error and a separate calibration failure. The collaborator fix at `d7a2f3ce` renames the helper and gives only the Windows success sweep a 12-second lease. [Earlier rearm failure](https://github.com/TryUniCAD/Kit/actions/runs/43779565898/job/133013444004), [repaired rearm cases](https://github.com/TryUniCAD/Kit/actions/runs/43781577583/job/133019771915)

The [hosted archive producer](../../Changes/Research/Controller/HostedPairedArchiveMergeParents.md) used the actual tested merge's first parent and checked the event base ancestry. At `41084574` and `7d662f29` it passed both archive checks, and the downloaded receipts matched their authenticated artifact digests. The separate consumer and batch release retain their pending evidence requirements. [Current hosted archive receipt](https://github.com/TryUniCAD/Kit/actions/runs/43774889237/artifacts/14186525068)

The [Fusion restart intent](../../Changes/Research/Workers/FusionOwnerRestart.md) binds the accepted Phase A result, cleared acknowledgement, retained fence and exact earlier process. The [main-thread readiness grant](../../Changes/Research/Workers/FusionRestartReadiness.md) verifies an idle Fusion process with zero open documents before issuance and consumption. The [exit observer](../../Changes/Research/Workers/FusionQuitObserver.md) records the exact owned macOS process exit under that fence. Its first hosted run passed the disappeared and mismatched peer cases and failed four arming scenarios. The fixture now preserves the observer's failure output. The [owner-directed replacement](../../Changes/Research/Workers/FusionReplacementLaunch.md) submits one exact-bundle launch request, records the new process, and separately checks accepted Phase B evidence on that same process. A [disposable AppKit witness](../../Changes/Research/Workers/AppKitQuitDelegateWitness.md) covers normal quit acceptance and cancellation. Hosted verification of the new fixtures, automatic graceful quit and signed-in Fusion verification remain open. The [hosted paired archive receipt](../../Changes/Research/Controller/HostedPairedArchiveGate.md) records the exact tested tree and the public discovery gate when that workflow step succeeds.

At `786736c55`, all three disposable AppKit delegate cases passed on hosted macOS. Four Python observer cases refused the recorded peer identity at arming. The replacement fixture separately failed before the Swift provider returned the live peer. The signed-in Fusion witness remains open. [Hosted macOS results](https://github.com/TryUniCAD/Kit/actions/runs/43770822331/job/132986201023)

At `47de6ad0`, all six Python exit-watcher cases and all three disposable AppKit delegate cases passed. The only hosted macOS failure was replacement launch. Its valid-bundle fence control refused the bundle before checking the fence. The [physical-path correction](../../Gotchas/Research/Workers/FoundationPrivatePathAlias.md) replaces the Foundation path alias comparison. [Earlier hosted macOS results](https://github.com/TryUniCAD/Kit/actions/runs/43772995626/job/132992935696)

At PR head `648ddf5c` and tested merge `7d662f29`, hosted macOS passed 143 cases with one Linux-only skip. The disposable replacement fixture rejected linked requests, changed pins, changed fences and duplicate launches. It also started the pinned bundle through LaunchServices and observed its normal exit. The licensed Fusion quit, replacement and native Phase B still need a signed-in macOS session. [Hosted macOS results](https://github.com/TryUniCAD/Kit/actions/runs/43774889237/job/132998931836)

The [A08c Cocoa quit bridge](../../Changes/Research/Workers/MacCocoaQuitBridge.md) at `1a7d999a` invokes the existing AppKit instance on the native main thread. The disposable process fixture loaded the exact Git-pinned bridge and passed in the 145-case hosted macOS suite at `b9efdb5e`. Licensed use remains open. [Hosted macOS results](https://github.com/TryUniCAD/Kit/actions/runs/43779565898/job/133013443832)

The [A08c guarded Cocoa quit](../../Changes/Research/Workers/FusionArmedCocoaQuit.md) at `9c5ab364` binds one request to the armed Darwin watch, exact accepted restart intent and idle, empty application. A fresh add-in keeps an outstanding automatic handoff fenced until it matches exact exit and authorized replacement evidence. The disposable process cases passed in the 154-case macOS suite at `3cd136ad`. A licensed Fusion run remains open. [Hosted macOS results](https://github.com/TryUniCAD/Kit/actions/runs/43781577583/job/133019772047)

The [recoverable Fusion queue receipt](../../Changes/Research/Workers/FusionDurableQueueReceipt.md) at `0c9e9722` seals the exact submission intent before A03 commits the pair. It can restore the same receipt from the bound plan and the two job definitions after an interrupted publication. Its interruption case passed on hosted macOS at `3cd136ad`. [Hosted macOS results](https://github.com/TryUniCAD/Kit/actions/runs/43781577583/job/133019772047)

The [resumable macOS owner coordinator](../../Changes/Research/Workers/FusionLifecycleOwner.md) at `03a21e5c` waits for the exact Phase B claim and advances guarded quit, replacement and accepted Phase B receipt publication. It keeps sealed ambiguous requests parked. The four coordinator recovery cases and the Swift launch-deadline refusal passed in the 158-case suite at `135e4b37`. Native Fusion acceptance remains open. [Hosted macOS evidence](https://github.com/TryUniCAD/Kit/actions/runs/43786827110/job/133036246862)

At `7e8e98b8`, the exact hosted Windows suite passed all 94 cases, including the three SOLIDWORKS rearm cases and the collaborator's renewable calibration lease repair. The macOS suite reached the 15-minute job timeout without publishing the lifecycle verdicts. The [macOS job budget](../../Changes/Research/Supervisor/MacSupervisorJobBudget.md) gives the full suite 20 minutes on the next run. [Windows run](https://github.com/TryUniCAD/Kit/actions/runs/43784421558/job/133028849181), [macOS run](https://github.com/TryUniCAD/Kit/actions/runs/43784421558/job/133028849064)

At `14f4a1f2`, all 95 hosted Windows cases passed, including the [standalone scope watchdog](../../Changes/Research/Workers/SolidWorks/ScopeWatchdog.md). The disposable collector and its child drained while an identical process outside the job stayed live. [Hosted Windows evidence](https://github.com/TryUniCAD/Kit/actions/runs/43788486237/job/133041436830)

The same revision passed 161 macOS cases with two platform skips. The [startup receipt](../../Changes/Research/Workers/FusionStartupProvision.md) and both [restart reservation](../../Changes/Research/Workers/FusionRestartResourceReservation.md) contention cases used disposable application processes. A signed-in Fusion session still needs to supply native Phase A and Phase B acceptance. [Hosted macOS evidence](https://github.com/TryUniCAD/Kit/actions/runs/43788486237/job/133041436716)

At `2bde5f07`, the [Fusion cold-start case](../../Changes/Research/Workers/FusionStartup/FusionOwnerColdStart.md) passed in the 162-case macOS suite with two platform skips. All 95 hosted Windows cases also passed. The P04 re-export refused its generated payload before the independent Linux supervisor stage. The [readback diagnostics](../../Changes/Research/Readers/SolidWorks/ParasolidReadbackErrors.md) retain the failing boundary on the next run. [macOS evidence](https://github.com/TryUniCAD/Kit/actions/runs/43791586077/job/133051099510), [Windows evidence](https://github.com/TryUniCAD/Kit/actions/runs/43791586077/job/133051099506), [Linux archive failure](https://github.com/TryUniCAD/Kit/actions/runs/43791586077/job/133051099512)

At PR head `27cb8d54` and tested merge `bcf9040b`, the macOS suite passed 164 cases with two platform skips. The [two-pair acknowledgement case](../../Changes/Research/Workers/FusionLifecycle/FusionPhaseBAcknowledgement.md) drained the lost reply before admitting the next pair. The [reset evidence case](../../Changes/Research/Workers/FusionLifecycle/FusionResetEvidence.md) replayed exact attempt identities and measured the disposable application's resident memory. Both cases used disposable app processes. Signed-in Fusion and the [owner's timeout archival](../../Changes/Research/Workers/FusionLifecycle/FusionOwnerProbeArchive.md) need their applicable follow-up evidence. [Hosted macOS evidence](https://github.com/TryUniCAD/Kit/actions/runs/43797562452/job/133069853452)

At `3cdcaca6`, the two-pair macOS case entered its replay barrier before confirming cleanup. The [fixture repair](../../Gotchas/Research/Workers/FusionLifecycle/FusionAckBarriersFollowCleanup.md) advances from the cleanup stage when the real acknowledgement has returned and the cleanup marker is visible. Hosted confirmation is pending. [Hosted macOS failure](https://github.com/TryUniCAD/Kit/actions/runs/43878525516/job/133337869233)

The supplemental two-body scope control holds Cut geometry fixed across All bodies, explicit A, and explicit A+B. The [earlier provisional SOLIDWORKS saves](../../Changes/Research/Workers/SolidWorks/AutomaticScopeRepeat.md) preserved both body owners and the same scope word despite distinct resolved stream hashes. The [typed archive replay](../../Changes/Research/Workers/SolidWorks/AutomaticScopeTypedCut.md) closes both Bosses, identifies the Cut sketch on the first Boss cap, and reaches both scope entries. The second Boss has a 5 mm blind depth and separate 10 mm start offset. The [terminal Cut replay](../../Changes/Research/Workers/SolidWorks/AutomaticScopeCutTerminal.md) binds both result choosers and the ordered atom/body pairs, reads the depthless through-all extent, and closes both 25,362-byte resolved streams.

The [licensed SOLIDWORKS run](../../Changes/Research/Workers/SolidWorks/ThroughAllScopeNativeEvidence.md) completed all three cases at `e3d1d66e` with independent reopen and rebuild. The [Fusion phase queue](../../Changes/Research/Workers/FusionPhaseQueue.md) accepts the same scope plan. Windows commissioning kept Phase A in `waiting_application` and Phase B in `waiting_evidence`. The licensed Fusion campaign and paired comparison remain open. [Fusion scope control](../../Changes/Research/FusionReadback/FusionScopeControl.md)
The [A04c active-partition replay](../../Changes/Research/Workers/SolidWorks/AutomaticScopePartitionGeometry.md) independently measures both automatic-scope solids and all four cap openings in the two retained saves. Body A measures 7,200 mm³ and B 600 mm³. The [native body identity replay](../../Changes/Research/Workers/SolidWorks/AutomaticScopeBodyIdentity.md) joins each solid to its typed resolved body through a reciprocal shell chain and its saved atom attribute. The [packaged classifier](../../Changes/Research/Readers/SolidWorks/ParasolidLoopRoles.md) corrects twelve holed cap faces across all eleven P04 variants. The [scope case checkpoints](../../Changes/Research/Workers/SolidWorks/ScopeCaseCheckpoints.md) keep completed native case evidence and distinguish authoring and reopen failures. A fresh licensed explicit campaign is still required.

The [A13 public route preflight](../../Changes/Research/Readers/Comparison/RectangleRoutePreflight.md) recorded the first public refusal in both directions and independently isolated the next SOLIDWORKS source-history guard behind the support check. Bidirectional native acceptance remains open.

The [A15 activity report](../../Changes/Research/Supervisor/OfflinePilotEventReport.md) replays recorded controller activity to a fixed cutoff. The [private pre-pilot report](../../Changes/Research/Supervisor/PrivatePilotEvidence.md) combines a fixed controller window with independently sourced interventions, agent intervals, acceptance evidence and GitHub job timings. The [acceptance timing report](../../Changes/Research/Supervisor/PilotAcceptanceTiming.md) records readiness-to-acceptance duration and measurement coverage when the attestation includes a pinned readiness observation. Two [offline commissioning batches](../../Changes/Research/Supervisor/OfflinePilotCommissioning.md) measured scheduling, scoped invalidation and recovery after an interruption. The two-week A15 pilot remains pending.
The archived evidence replays and licensed readbacks above used their pinned inputs. Automated test suites run in hosted CI.

At e6cf245e, hosted Linux Pyright and the deterministic inference gate passed. The path policy still rejects four vendor DLL paths from earlier commits. The guard scans incoming ancestry and the new work passes the same guard on its own commit range. The PR remains open with its history preserved. [Hosted Python quality](https://github.com/TryUniCAD/Kit/actions/runs/43886272049/job/133365157974), [hosted inference](https://github.com/TryUniCAD/Kit/actions/runs/43886271791/job/133365360277), [path policy](https://github.com/TryUniCAD/Kit/actions/runs/43886272139/job/133365154858)

A16 includes richer part histories, assemblies, configurations and drawings, and additional CAD families. Each feature, format version and direction needs independent native acceptance after A13 and A15. The prior NX, CATIA and Creo pull requests closed without merging and supply research history for that audit. [Conversion backlog](../../Maintenance/ConversionBacklog.md#work-register), [NX PR](https://github.com/TryUniCAD/Kit/pull/115), [CATIA PR](https://github.com/TryUniCAD/Kit/pull/116), [Creo PR](https://github.com/TryUniCAD/Kit/pull/117)

All forty-one reported review threads were resolved at this checkpoint, but both configured native review reports were failed, one reported that review did not finish, and there was no approval for this head.
Green PR CI therefore did not establish readiness.
GitHub independently reported `REVIEW_REQUIRED` and enforced one approving review, code-owner review, last-push approval and resolved threads.
The PR merge-queue report does not establish successful heavy acceptance on an actual merge-group candidate.
No queue enrollment or merge was requested or performed.

## A08d deterministic research CLI compatibility

Owner: jdharcourt. Delivery: [separate CLI PR #119](https://github.com/TryUniCAD/Kit/pull/119).
The user clarified that the installed CLI belongs in its own PR and must remain compatible with PR #94's tools.
The CLI implementation, CLI-only tests, packaging changes, and guides are removed from this PR without rewriting history.
The research readers, controller, supervisor, export safeguards, and native decoding repairs remain here.
Compatibility checks in the separate PR select a pinned PR #94 checkout and preserve its existing document/receipt and runtime contracts.
No automatic model runner, persistent session-artifact ingestion, or native conversion qualification is claimed.

At PR #119 head `10f19a046a75d0409631eeb447af85167369132d`, [Linux research compatibility](https://github.com/TryUniCAD/Kit/actions/runs/43666848649/job/132668016477) passed seventeen cases with one platform skip, and [Windows research compatibility](https://github.com/TryUniCAD/Kit/actions/runs/43666848649/job/132668016227) passed seventeen cases. Both jobs checked out PR #94 revision `b86f30c7e41abdc3812ada795a193377f6ddd220` explicitly.
The independently registered [CLI conversion/inspection gate](https://github.com/TryUniCAD/Kit/actions/runs/43666848335/job/132668015805) failed twelve kind-classification cases with 617 passes, so PR #119's CI aggregator failed. Research protocol passes do not make that separate PR ready, and they do not verify later PR #94 heads. That failed checkpoint is superseded by the results below; CLI changes remain in PR #119.

At PR #119 head `ffc86c978ebce37b855c9665b08780e311b94ff4`, [Linux research compatibility](https://github.com/TryUniCAD/Kit/actions/runs/43669001024/job/132674633472) passed seventeen cases with one platform skip in 67.10 seconds, and [Windows research compatibility](https://github.com/TryUniCAD/Kit/actions/runs/43669001024/job/132674633505) passed seventeen in 80.96 seconds. Both still pinned PR #94 `b86f30c7e41abdc3812ada795a193377f6ddd220`. The [conversion/inspection gate](https://github.com/TryUniCAD/Kit/actions/runs/43669001060/job/132674633067) passed all 639 cases in 381.82 seconds and the [CI aggregator](https://github.com/TryUniCAD/Kit/actions/runs/43668999659/job/132674630942) passed.

PR #119 merged into `main` at `249cf7dcde6197c41fafb052eda8afb210bcf49e`. Synchronizing PR #94 brings in that implementation and retains both sets of hosted checks. The next compatibility run selects the installed CLI and a separate research checkout at the workflow candidate SHA on Linux and Windows. A merge-queue shard uses the same checkout rule when it selects research CLI cases. [CLI delivery](https://github.com/TryUniCAD/Kit/pull/119), [candidate compatibility](../../Changes/Commands/ResearchCandidateCompatibility.md)

The two compatibility jobs for `a006c275` independently checked the installed CLI and isolated research checkout at the workflow merge SHA `8d66aa9b38bb3f436678cdad6af3206d0189fb51`. Linux passed 27 with one Windows-only skip and Windows passed 17. [Linux](https://github.com/TryUniCAD/Kit/actions/runs/43745878592/job/132908934845), [Windows](https://github.com/TryUniCAD/Kit/actions/runs/43745878592/job/132908934840)

PR head `b9efdb5ee15da0f802880b97816a8422865545b4` repeated the installed CLI verification on exact tested merge `e60486e0532b92b66a5637a490acea934cb03959`. Both jobs asserted that the installed source and the physically separate research checkout matched the candidate SHA. Linux passed 27 cases with one Windows-only skip. Windows passed 17 cases. The result completes the installed CLI compatibility milestone for the selected reader, receipt, controller and supervisor contracts. Native qualification remains open under its owning steps. [Linux compatibility](https://github.com/TryUniCAD/Kit/actions/runs/43779565898/job/133013443659), [Windows compatibility](https://github.com/TryUniCAD/Kit/actions/runs/43779565898/job/133013444080)

### A08d-PinnedReaderBatches: pinned corpus reader overhead

Codex owns this checking task on `codex/pinned-decoder-batches`, based on main `14570404846c8aa1f90b02e68d6f70a419719ca7`.
Delivery is [PR #279](https://github.com/TryUniCAD/Kit/pull/279).
Dependencies are the A04a and A05a readers, the sealed A02 corpus, and the A08d CLI bridge.
The scope covers Git transport for both formats, the additive SOLIDWORKS batch, and the feature inventory session.
The exit requires public CLI timings, exact neutral byte comparisons, intact pin and refusal behavior, current-head CI and configured review.
At reader revision `654f00108c3e151c28b5e3e84eb48bd2ff7f9f2a`, the three-part SOLIDWORKS median fell from 37.20 s to 17.97 s.
The eight-part Fusion median moved from 16.93 s to 17.01 s with fifteen fewer blob processes.
The measured neutral documents matched exactly in both comparisons.
See the [change entry](../../Changes/Research/Offline/PinnedReaderBatches.md).

### A08d-FileScopeAttribution: stream provenance for strict Fusion inputs

The Codex shared encoder worker owns this checking task on `codex/deterministic-encoder-admission`.
Delivery is [PR #298](https://github.com/TryUniCAD/Kit/pull/298), based on the [encoder round-trip branch in PR #297](https://github.com/TryUniCAD/Kit/pull/297).
Dependencies are the A08d file-driven CLI, source-bound Fusion decode layers, and the container member inventory.
The exit requires a real CLI run with strict features, source-bound partial spans, and both saved reports.
The existing partial-only P04 run must preserve its recipe selection and incomplete coverage result.
Both installed CLI cases passed on Windows at `d3b2cb982c` in 84.79 seconds. Hosted verification and review remain pending.
See the [change entry](../../Changes/Research/Encoder/FileScopeAttribution.md) for the range and qualification limits.

## A08h-FusionOffsetStart20261127

Codex owns this checking campaign on `feat/fusion-offset-start-20261127`, based on freshly fetched main `91a73de348894a5791a51b977cd6fe0fe677a617`.
Dependencies are A03, A05a, A08h, the existing catalogue and native workers, and the exclusive serialized Fusion API resource.
Claims are recorded on PRs #94 and #158; delivery is [PR #395](https://github.com/TryUniCAD/Kit/pull/395).
The [package](../../../re/Fusion/OffsetStart20261127/README.md) measures unequal untapered circular two-sided NewBody extrusions with positive, negative and zero OffsetStart values.
Both distances and the signed start offset have independent edit/restore/rebuild/save/reopen observations; radius, placement and frame are authoring contrasts.
Swapped sides and two sealed parameter holdouts distinguish distance roles from offset translation.

Source `1647204042fca11349eb62a4e495387204648c8b` retains 57 native files and 79 API observations on Fusion `2706.1.17`.
The frozen reader checkout at the base above matches all 1,140 native comparisons and parses 114 BRep initial tables.
Strict decoding rejects all 57 explicit OffsetStart states; partial replay retains 57 documents and receipts with no reader errors.
The first two offline attempts failed a manifest-prefix check; corrected jobs retain the same source bytes and preserve the failures.
All 27 fresh processes passed 405 lifecycle, process and control comparisons under the single native controller resource. The oracle was released idle without a recovery marker. Current-head CI and configured review remain required.
No shared decoder, catalogue-builder or worker source changes are included. Models are off.

Exit requires complete revision-bound lifecycle and control evidence, sealed files/documents/receipts, retained refusals and counterexamples, current-head CI and configured review.
Complete portable source admission, ASM4 source-to-BODY identity, independently driven sketch edits, other operations and editable target conversion remain unfinished.
The [change entry](../../Changes/Research/Campaigns/FusionSignedOffsetStartContrasts.md) records scope and replay.
The Planning register remains separately owned and unmerged on PR #392; retain this child for later stable linking and view regeneration.

The user explicitly expanded this campaign to 27 modelling cases and 139 native saves.
The expansion source `c3a229ecfb1195447b9a532cc66dc975f77418b6` adds 82 archives and 114 API observations, including fractional/extreme distances, large signed offsets, a sign-crossing edit, a YZ frame and four more sealed holdouts.
All 2,780 native comparisons and 278 production BRep initial tables pass across both groups.
Strict reading rejects all 139 at the existing offset-start guard; partial replay preserves 139 documents and receipts with zero reader errors.
The initial eleven fresh processes passed 165 lifecycle/control/process comparisons; the sixteen expanded processes passed another 240. All source/control hashes and independent edit, restore, rebuild, save and reopen observations agree.
The initial and expanded source commits and reader checkout remain independently pinned; models remain disabled.

## A08h-FusionTwoSidedDraft20261127

Codex owns this bounded campaign on `feat/fusion-two-sided-draft-20261127`, based on fresh main `18b41b98c96fd123a11d1ae0d1cda29b9d9746ed`.
It depends on A03, A05a, A08h, the existing catalogue and native script workers, and the licensed THY-PC Fusion resource.
The child claim and progress are recorded on PR #94. Delivery: [PR #394](https://github.com/TryUniCAD/Kit/pull/394).
The [package](../../../re/Fusion/TwoSidedDraft20261127/README.md) retains unequal two-side circular extrusions with independent signed draft angles.
Discovery varies each distance and draft, radius, placement and frame, with swapped-side counterexamples and two parameter holdouts.

Source commit `c2f00415b3f48dea33b349dcc43048509db3568d` contains 68 native archives and 101 matching API observations on Fusion `2706.1.17`.
The existing native helper matches all 1,224 side-distance, taper-role, operation, profile and ownership comparisons.
Strict reads accept two untapered controls and reject 66 drafted states; explicit partial replay preserves all 68 outcomes and receipts.
The research helper's ASM4 body-identity reconstruction limit remains separate from known width-aware production parsing.
The original script-size refusals remain retained. Revised template generations use one intact known control measured before and after each fresh process.

Eleven distinct fresh processes passed all 198 lifecycle, process and control comparisons.
The oracle was released idle with no recovery marker.
Status is checking on PR #394 after integration with main `cdee122fd647511c635758ea14fe9c9bbc964796`; current-head CI and configured review remain required.
Exit requires sealed committed inputs, complete source/lifecycle observations, retained strict refusals and counterexamples, current-head CI and configured review.
No model, shared decoder, catalogue-builder or worker change is claimed. B02–B05 and editable target conversion remain unfinished.
The [change entry](../../Changes/Research/Campaigns/FusionIndependentTwoSidedDrafts.md) records the evidence boundary.
Planning remains unmerged on PR #392; retain this established child claim for stable scope linkage after that integration.

## A08h-Placement20261123: decimal native reader evidence

Codex owns this evidence publication on `feat/native-placement-decoding-20261123`, from main `f643a3dd01555bc18cc49aa973cf3f7d3ff21ad2`. Delivery PR is [#274](https://github.com/TryUniCAD/Kit/pull/274).
The [package](../../../re/NativePlacement2026/README.md) retains 47 complete native batches, one COM failure, 143 saved native files and all 255 committed-input replay outcomes. One expected after-control is missing.
Dependencies are merged PRs #263, #265 and #267, the deterministic controller and licensed source workers. All executable capture/replay work has settled; publication CI and configured review remain pending.
[PR 270](https://github.com/TryUniCAD/Kit/pull/270) owns the SOLIDWORKS attachment implementation. Its exact `78a1367e81b5748702289c2b2e733f24576df46e` candidate passes 138 comparisons on 69 fresh complete-batch inputs. [PR 269](https://github.com/TryUniCAD/Kit/pull/269) owns the remaining Fusion placement/sign investigation; this scope supplies fresh decimal controls.
The exit requires sealed hashes, sanitized provenance, native/neutral comparisons, retained refusals/failures and current-head publication readiness. Numerical source acceptance is limited to the recorded cuboids. Full semantics, generative writing and editable target conversion remain open under B02–B05; this task does not duplicate either owning PR or close those milestones.

## A08h-CutsRevolutions20261123: cut and revolution evidence

Task `A08h-CutsRevolutions20261123` is owned by Codex on `feat/native-feature-campaign-20261123b`. Delivery PR: [#278](https://github.com/TryUniCAD/Kit/pull/278).
Dependencies are merged PRs #158/#207, the verified catalogues, existing controller and licensed personal API.
The [campaign summary](../../../re/CutsRevolutions2026/README.md) retains exact native scopes, cut sign failures, correction attempts, COM failures and strict reader outcomes.
The same scope now repairs signed Fusion depth authoring and qualifies plain negative millimeter literals in the production reader against native discovery and parameter-holdout inputs. Exit requires measured public CLI decoding, retained conversion refusals, complete outcome accounting and current-head CI and configured review.
Native integration gaps, complete sketch and feature semantics, and editable target conversion remain open under B02–B05.
Existing SOLIDWORKS PR #121 and revolution PR #244 retain their separate delivery ownership.

## A08h-LargeSolidWorksBatches: larger fresh verification groups

Codex owns the scope on
[`codex/solidworks-large-verification-batches`](https://github.com/TryUniCAD/Kit/tree/codex/solidworks-large-verification-batches).
It builds on the paired-case batching delivery in
[PR #288](https://github.com/TryUniCAD/Kit/pull/288). New plans group up to
twelve cases while older plans retain their immutable jobs. The exit requires
revision-bound Windows preparation, previous-job compatibility, native
authoring and independent reopen of a full batch, and current CI and review.
See the
[change entry](../../Changes/Research/Supervisor/Catalogue/LargeSolidWorksVerificationBatches.md).
A licensed run accepted 12 selected cases and 111 archives at
`1afeb59cc9a86f5e8a7ce981126a254073a806ac` with two normal process exits.
All twelve offline decoder jobs completed. Hosted CI and review remain open.

#### A08h-RimFillet20261125: circular rim fillet read/write packs

Codex owns this checking task on `feat/native-conversion-campaign-20261125`, based on main `66d4f5b856833833bbf67fe62a61c3450d8dc76f`.
Delivery: [PR #301](https://github.com/TryUniCAD/Kit/pull/301).
Dependencies are the native API, source-free constructor, controller and typed codecs.
The [pack](../../../re/Fusion/RimFilletPack/README.md) retains 48 passing native checks, 12 exact generated-payload cycles, five native-source cycles and seven snapshot-width refusals.
All strict neutral and public conversion refusals remain explicit.
The exit requires revision-bound native evidence, shared-suite regressions, current-head CI/review and retained failures.
The bounded width repair now has 22 passing complete-model/native comparisons, six measured depth edits and four post-freeze cases in the [qualification pack](../../../re/Fusion/RimFilletPack/Qualification/Audit.json). Original failures remain retained. Current-head CI/review remains the delivery gate; B02–B05 and complete neutral conversion remain unfinished.

## A08h-FusionUnequalAxis20261127

Codex owns this bounded research campaign on `feat/fusion-unequal-revolve-20261127`, based on fresh main `331ef8ce95f7e46814c5086110be9a23478ca8a8`.
The [package](../../../re/Fusion/UnequalAxis20261127/README.md) retains unequal two-sided solid NewBody revolutions about explicit TwoPoints construction axes.
Dependencies are A03, A05a, A08h, the existing catalogue and native API workers, and the licensed private Fusion oracle.
The child claim and progress are recorded on PR #94.
Delivery is [PR #393](https://github.com/TryUniCAD/Kit/pull/393), a separate scoped PR as explicitly requested.
Planning is absent from this task's fetched main; retain this child for later linking to its stable register.

The source checkpoint `233985bac73d454f6df22e44dd3cad06bb92f7da` contains 46 native archives and 57 matching API observations.
Independent angle, axis-origin, axis-direction, radial-offset and axial-offset contrasts include reversal, swapped angles and two combined holdouts.
The [change entry](../../Changes/Research/Campaigns/FusionUnequalConstructionAxisRevolutions.md) records the evidence boundary.
Eleven fresh native processes passed 132 lifecycle comparisons, including the two holdouts, with healthy controls.
The oracle was released idle with no recovery marker.
Status is checking for publication; pinned reader outcomes and failed attempts are retained in the package.
Independent numerical and provenance audits found no actionable findings in the published evidence.
Configured approval remains unavailable: the native review service reports an expired trial and no remaining credits.
Its green skipped-review status does not supply approval. Current-head PR CI and merge-group acceptance remain separate.
The initial path-policy failure was repaired by placing the new transport gotcha in the existing runtime topic folder.
Strict refusals, partial receipts, eight point-provider prefix refusals and the separate research helper's ASM4 limitation remain explicit.
No shared decoder, worker or production support boundary changes.

Exit requires sealed native hashes, independent edit/restore/rebuild/save/reopen measurements with healthy controls, deterministic committed-file comparisons and current-head CI and review.
Full support-provider semantics, general reconstruction, independently edited axis/profile drivers and editable cross-format acceptance remain unfinished.
This child does not close B02–B05 or infer unsupported grammar from absent public projection.

## A11b-GeneratedSnapshot20261126: independent snapshot research

Task `A11b-GeneratedSnapshot20261126` retains Stephen316 as original delivery owner.
The bounded merge and evidence repair is owned by jdharcourt, T3 Code Codex
session `7c7c9f21-c0a8-4401-9e6b-f585d2f09669`, runner OpenAI.
Delivery is [PR #318](https://github.com/TryUniCAD/Kit/pull/318), branch
`codex/fusion-generated-snapshot`, dependent on #313 and A05c under A11b.
Status is blocked: native receipts and their storage location remain unrecovered.
The generated request/snapshot and strict JSON process evidence remains bounded
to producer `382af3ea57c5fdbe74b8271c9cb6711aa96ec18a`; the historical
native summary is unverified and does not close qualification.
The exit requires current-head CI and configured approval for the bounded
research delivery, and separately audited raw controls, native measurements,
independent edits and save/reopen evidence for native qualification.
Full graphics, previews, face selection and public publication remain open.
No CAD resource is reserved. Native project status, runtime and assignee sync
remain pending because the authenticated token lacks read:project.
The explicit planning claim is retained in Links.json.

## A16-DecodedReadWrite20261127

Queue candidate `cd76f8ac01e3bd1a6ad8a8e435cc34cc7cda27d4` failed three jobs because reader progress exposed later unchanged strict refusal boundaries. The [native refusal compatibility repair](../../Changes/Ci/Testing/Refusals/NativeRefusalCompatibility.md) changes two test files only: exact destination-specific rim errors and the cold resolved-manager refusal, with source-file/archive-stream immutability retained. Accepted dependency updates are integrated at main `abf487face65f1e88e7bf1a82095c19b5f0c0315`. All39 selected process cases pass against the [recorded source-bound composition](../../Changes/Ci/Testing/Refusals/NativeRefusalCompatibility.json); fresh hosted CI/review and complete Windows/Linux candidate acceptance remain pending. No production or native-acceptance requirement changes; project synchronization remains unavailable.

T3 Code Codex `/root` continues the authorized queue integration on `fix/pr397-conflicts-20261130`, delivery PR #397, merging accepted main `948436f2aa440e18642270d7c9935efb7c2af7a1` into head `908ce3b994f980491f8264bf15a351d4d6ca7e42`. Only generated views conflict; merged source records and the existing generator are retained. The [accepted-main verification](../../Changes/Fusion/Readers/FusionAcceptedMainIntegration.md) records 105 passing SDK/CLI process cases in 103.15 seconds with uv0.12.5 and Python3.14.6, including cold-read and format-specific measurement dispatch. Fresh current-head CI, configured review and complete native queue acceptance remain pending. The separate #340/#343/#345 reader stack remains blocked by required #121 implementation, which the user excluded; no reader ownership or native acceptance claim changes. Native project synchronization remains unavailable.

The 2026-11-30 conflict repair by T3 Code Codex `/root` on `fix/pr397-conflicts-20261130` integrates main `e256f46be00f033df297b769d39ad7309c00d5d7` into delivery PR #397. It retains independent planning claims and combines style-owner admission with frame and offset validation. Existing native acceptance gaps and the project access blocker remain unchanged.

Codex owns the user-requested full decoded SOLIDWORKS/Fusion SDK and CLI read/write programme on `feat/decoded-cad-read-write-20261127`, from fresh main `91a73de348894a5791a51b977cd6fe0fe677a617`.
Status is active; delivery is [PR #397](https://github.com/TryUniCAD/Kit/pull/397). Full implementation and native acceptance remain unfinished.
Review follow-up on head `8931f6853d76a618e1e7f90f057e1f34db72f587` repairs historical Windows audit selection for the two new CAD suites. Twelve selector process cases passed; [evidence and limits](../../Changes/Ci/Testing/HistoricalCadSuiteSelection.md) retain remote Windows and merge-group acceptance as pending. Owner is Codex root, T3 session `35f4eae9-0c26-4494-81bc-446f70f8226e`; no native resource is claimed. Complete reviewer source coverage remains independently blocked.
Dependencies are the existing A04/A05/A11/A12/A13/A14 contracts, recorded native sources, proven grammar, shared research controller and licensed exclusive oracles.
The claim and coordination are recorded on PRs #94, #121 and #299; existing PRs #244/#297/#299/#303/#396 retain their delivery scopes.
Planning PR #392 is merged; the decided parent and eight children are linked in [repository planning](../../Planning/Links.json), with generated views and stage-specific evidence. Project synchronization retains its separately reported access and ownership limits.

| Child                              | Decided scope                                                                                            | Owner                   | Status | Exit                                                                                                                                                              |
| ---------------------------------- | -------------------------------------------------------------------------------------------------------- | ----------------------- | ------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A11-GeneratedOffsetSpan20261127    | Source-free XY circular two-sided signed-offset generation and SDK/CLI admission                         | Codex root              | active | Complete generated field rules, native held-out edits/restoration/rebuild/save/fresh reopen, strict public reads/writes and shared-suite acceptance               |
| A11-CircularStatePromotion20261127 | Complete typed-state preservation and candidate qualification for existing circular extent readers       | Codex Fusion worker     | active | Exact generated candidates pass native lifecycle and source preservation; neutral-distance generation remains distinct                                            |
| A12-ReverseBlindBoss20261127       | Generative reverse blind line-loop boss direction and coupled reader/body proof                          | Codex SOLIDWORKS worker | active | Native source-admitted direction/body grammar and held-out editable generated candidates pass public SDK/CLI and native acceptance                                |
| A11-DualDraftGeometry20261127      | Generic two-sided circular draft BRep and complete mass comparison against committed native observations | Codex Fusion worker     | active | Independent side geometry, complete mass tensor and archive counterexamples pass; strict projection retains separate identity, snapshot, material and scene gates |

`A11-DualDraftRead20261127` is a decided active child owned by Codex root, with live-history/tag and saved-snapshot validators delegated to the two existing workers.
Its scope is strict SDK/CLI reading of independently drafted XY circular two-sided NewBody sources from the committed native corpus.
Dependencies are the complete analytic geometry/mass proof, existing graph/parameter/material/scene policy and separately owned offset work in PR #396.
Exit requires full parameter, identity, live-history, snapshot and auxiliary validation, source-backed SDK/CLI measurements and serialized refusal counterexamples.
Public writing, native acceptance and non-XY placement remain separate unfinished requirements; no oracle session is requested.
Its composed public proof reads 54 drafted XY states plus two controls, retains twelve XZ refusals and rejects 42 serialized corruptions.
All 371 combined integration cases pass, and sixteen pre-existing control documents retain their exact hashes against the previous pinned SDK.
The [source-bound receipt](../../../re/Fusion/DecodedPromotion20261127/DualAdmissionPublic/Verification.json) retains static checks, independent review and failed fixture attempts.
The completed [pinned CLI replay](../../../re/DecodedReadWrite20261127/README.md#independent-draft-reader-replay) at `2d40034ae` records 56 strict reads and twelve refusals, exit `3`, with all 114 artifacts retained.
Accepted receipts keep their native acceptance finding and unqualified status; no conversion acceptance is inferred.

The [change entry](../../Changes/Research/Encoder/Promotion/Decoded/DecodedFeatureWriterPromotion.md) links both complete family inventories and revision-bound prototype evidence.
`A11-DualDraftFrame20261127` is a decided active offline child, owned by Codex root with the existing two workers.
It investigates the twelve stored XZ circular draft sources, deriving frame rules from `frame` and reserving `holdout_a` for verification.
Dependencies are the completed bounded XY reader, source API transforms and complete live/snapshot correspondence.
Exit requires actual frame/axis ownership, world-space geometry and mass, strict SDK/CLI reads, preserved XY controls and encoded frame counterexamples.
No shared decoder change is authorized until the frame rule and ownership are recorded; native writing and acceptance remain separate.
The recorded source-selected rule now passes six discovery and six reserved XZ states without refitting.
The composed public reader admits all 68 source files, including the twelve earlier placement refusals, with world geometry and mixed-space snapshots preserved.
The original 56 XY document hashes remain identical against pinned SDK `2d40034ae` after canonical identity compatibility was restored.
The [frame source receipt](../../../re/Fusion/DecodedPromotion20261127/DualFramePublic/Verification.json) retains encoded counterexamples, historical source versions and exact verification.
All 442 composed integration cases pass. The separate [clean pinned CLI replay](../../../re/DecodedReadWrite20261127/README.md#principal-frame-draft-reader-replay) at `6087ed24c` reads all 68 committed sources strictly, with zero refusals/partial/error outcomes, exit `0`, and 138 exact artifacts retained.
All receipts retain their independent acceptance finding and unqualified status; writing and conversion remain unfinished.
Thirteen source-free Fusion span candidates pass typed equality and 117 role/cache comparisons; sixteen separate reconstruction candidates pass 128 graph checks and 48 state cycles.
SOLIDWORKS reverse candidates and genuine saved controls retain their explicit typed-grammar, geometry and native-acceptance gaps.
The subsequent offline phase adds bounded reversed cold-part reading and carries neutral reversal through the existing generative preparation pipeline.
Fifty-nine combined SOLIDWORKS archive/process integration cases pass, including forward compatibility and atomic refusal of missing or mismatched measurements.
Six neutral candidates regenerate the committed hashes after cold SDK reading and JSON restoration.
The [reader entry](../../Changes/Solidworks/Inspection/Parts/SolidworksReverseColdBoss.md) and [preparation entry](../../Changes/Solidworks/Construction/SolidworksReverseBossPreparation.md) state the exact boundary.
The Fusion child adds a generic independent-side BRep builder and compares actual committed journals with recorded API observations.
Its 80 archive integration cases include 748 complete mass-cache comparisons and eleven serialized mass counterexamples.
At that geometry-only checkpoint, persistent tags/progenitors, full snapshots and material/scene/graphics admission remained unfinished; the later bounded XY and principal-XZ reader phases above implement their recorded strict source boundary.
Production acceptance flags and exact native measurement gates remain unchanged.
The native API status request timed out before any job submission; native candidate validation is waiting for transport recovery while offline implementation continues.
Exit for the full task requires every evidenced decoded family to have complete semantic reading and donor-free generative writing through the shared SDK/CLI, with independent target acceptance and current-head CI/review.

Pinned background CLI replay at source `4a29c48fc` and SDK `7ce58d396` accepts sixteen Fusion reconstructions, retains thirteen generated-span refusals and thirteen explicit fallback outcomes, and accepts three SOLIDWORKS forward candidates while refusing three reversed candidates. [Documents, receipts and outcomes](../../../re/DecodedReadWrite20261127/README.md#committed-file-cli-replay) remain retained.
Those replay outcomes describe the earlier checkpoint; the bounded reversed reader phase retains them and requires a separately pinned current-source replay.
The subsequent [clean pinned replay](../../../re/DecodedReadWrite20261127/README.md#bounded-reversed-reader-replay) at `08df1da93` reads all six SOLIDWORKS candidates with models and native calls disabled.
Each new receipt retains forty unresolved items; full conversion and native qualification remain unfinished.
The original failed supervisor setup and its separately submitted successful host-execution job remain distinct evidence.

### A12-ColdCliParity20261127

Codex root owns this decided active A16 child on PR #397. Scope is ordinary CLI parity with the existing exact measured SOLIDWORKS cold-read regeneration route; dependencies are `IsColdRead`, complete `CheckColdRead` equality and unchanged native measurement publication. Existing broader writer owners retain their scopes. The inventory audit reproduces two SDK successes and two CLI refusals at `NativeFeature` for the same measured Skew/Step inputs. Exit requires archive/process SDK/CLI parity, exact output hashes, altered-source and stale/missing receipt refusals, preservation of destinations and current-head checks. No new native acceptance is inferred.
The final archive/process run passes all 79 cases; the [exact parity proof](../../../re/solidworks/DecodedPromotion20261127/ColdCliParity/README.md) retains both SDK/CLI outputs, existing native reports, failures and source-bound verification.

### A11-RimFilletRead20261127

Codex root owns this decided active A16 offline child on PR #397, with the existing Fusion evidence worker. Scope is complete neutral recovery for the 22 measured constant-radius top circular-rim fillet sources retained by merged PR #301. Dependencies are its typed/native evidence, owned radius and selected physical rim, complete live/snapshot geometry, mass, materials, scene and source-history preservation. PR #301 delivered snapshot transport and retained neutral projection as unfinished; no active overlapping owner was found on that merged delivery. Initial work records missing semantic joins before any shared reader change. Exit requires frozen rules on discovery inputs, sealed independent verification and serialized counterexamples, public SDK/CLI source reads and complete control preservation. Writer generation and new native lifecycle acceptance remain separate requirements. Models and CAD API calls remain disabled; no oracle lease is acquired.

The rim child now implements the bounded strict SDK/CLI reader: all 22 source archives preserve their selected physical rim, four live roles and six files' unused user height, with complete graph, live history, snapshot and mass proof. The neutral `RadiusFillet` definition binds IDs rather than copied values and rejects malformed selection/body/predecessor/profile histories. Its 22 offline radius edit/restoration predictions match recorded native observations; source output remains read-only. The composed integration run passes all 775 relevant cases, including prior Fusion, SOLIDWORKS and CLI controls. [Reader contract](../../Changes/Fusion/Readers/FusionCircularRimReader.md), [bound model](../../Changes/Interchange/Fillets/BoundRadiusFillet.md), [public evidence](../../../re/Fusion/DecodedPromotion20261127/RimPublic/README.md). The original eleven mass refusals, snapshot representation failures, six unused-height refusals and initial fixture mistakes remain retained. A new central-tensor hypothesis uses unchanged tolerances and a separately frozen six-source comparison; the subsequent rim pass is explicitly post-exposure. The [clean committed-file replay](../../../re/DecodedReadWrite20261127/README.md#circular-rim-reader-and-compatibility-replay) at `bcabfa069ab3dd0547e031341ec547aefe255b68` admits all 22 rim and 68 preceding draft/control sources strictly, with zero rejected/partial/error outcomes and exit `0`; all 182 exact artifacts retain unqualified/native acceptance findings. Current-head checks remain separate; full A16 writing/native acceptance is unfinished.

## A16-ConversionContracts20261202

The exact complete five-module preflight passes all72 cases without skips in10.95 pytest seconds at `c2f35b869d5d1d1fbc7244a94b3aeedfdc580105`, using matching CLI/research Git roots and the installed launcher. All73 existing phase/aggregation process checks pass in4.55 seconds; direct aggregation rejects every unsuccessful outcome for the new required PR report. The [receipt](../../Changes/Ci/Testing/Refusals/ConversionContractPreflight.json) records source hashes and separate shallow-fixture proof. The hosted job at `afab2650a069be42c90fe5611f21219a1412008f` subsequently passes all 72 cases in 18.77 pytest seconds and 61 total job seconds including setup. All 72 PR checks and configured approval pass on that revision; complete candidate acceptance remains pending.

Codex root through T3 Code `/root`, gpt-6.1-sol high, owns the user's requested permanent PR conversion-contract preflight on delivery PR #397 and branch `feat/decoded-cad-read-write-20261127`, integrated through local `fix/pr397-conflicts-20261130`. This bounded CI scope reuses the existing serialization, SDK JSON and installed-CLI compatibility modules and shared workflow pins and phase selection. It has no new native-resource claim and retains the format owners and their acceptance gaps.

Candidate `c7fada9134d375d3f6ad057d51edf784bf12f8b5` exposed two exact-registry fixtures that omitted the deliberately registered `RadiusFillet` model. Prior candidates exposed obsolete strict-refusal diagnostics after reader progress. The [conversion contract preflight](../../Changes/Ci/Testing/Refusals/ConversionContractPreflight.md) records the current repair and exact verification. Exit requires corrected exact type/key contracts, full selected modules in PR CI, current-head CI/review and complete candidate acceptance. The user explicitly authorizes this targeted PR coverage even if observed job duration exceeds the existing45-second allocation threshold. Native project synchronization remains unavailable; native CAD acceptance is not established by this scope.

PR #296 documentation-only main `075bb51f35f79de903add5ec72c8bb2eedb809a0` is integrated into the preceding approved `afab2650a069be42c90fe5611f21219a1412008f` head. The existing generator resolves three generated planning conflicts from combined sources; executable sources, test coverage and CI gates are unchanged. Fresh merged-head CI and configured review remain required before queue enrollment. Native project synchronization is still unavailable.

## SwarmFusionQueue20261202

T3 Code Codex `/root` owns the authorized PR #441 queue integration on local `fix/pr441-main-integration-20261202`, publishing to existing `codex/fusion-closure-20261201`. It combines previous head `ca891c4dc80548bd373ece1d23eb2d614cff51a4` with accepted main `01fc9a04d4c6397dd1deb2cfa719199447904f37`. Existing feature owners and unfinished native acceptance remain unchanged. The bounded repair retains accepted source guards, reconciles independent Fusion frame behavior, and moves seven added promotion change entries into focused folders without changing the path limit. Fresh current-head checks, configured approval and native queue acceptance remain required. Native project synchronization is unavailable. The [integration entry](../../Changes/Fusion/Readers/FusionClosureMainIntegration.md) records verification and remaining limits.

The composed verification passes 233 SDK reader cases in22.93 seconds and 78 wider process cases before exposing three stale unmeasured-publication expectations. The repaired complete source-attribute directory passes all7 cases in18.20 seconds while retaining exact unqualified generation, false acceptance flags, strict measurement refusal, occupied destination/source custody and source-extension rejection. Both complete attribute modules now run in the existing PR conversion-contract job. All73 phase/aggregation process cases pass in4.27 seconds. The [source-bound receipt](../../Changes/Fusion/Readers/FusionClosureMainIntegration.json) retains the original failures and repaired verification separately. Fresh hosted CI/review and complete candidate acceptance remain required.

The published integration head `dcb0e0c2ffbecb98a73ad5c7c192f34d7442103b` has 63 passing visible check runs and a verified configured approval. GitHub now blocks all nine existing trusted `pull_request_target` metadata workflows at startup under its December 2 public-repository default policy. Required CI Agg is absent, so enabled auto-merge has not enrolled the PR. The [event-policy gotcha](../../Gotchas/Ci/Scheduling/GitHubTargetEventPolicyBlocksAggregation.md) records the exact failed run. A narrowly scoped nine-workflow event-policy proposal is prepared for explicit administrator authorization; security policy and branch protections are unchanged. Complete queue acceptance remains required.

On 2026-12-03 the repository administrator explicitly approved the prepared nine-workflow Actions event policy. Creation and separate readback verified active policy `20467` with the exact selected paths and `pull_request_target`/`merge_group` events. The [policy entry](../../Changes/Ci/Scheduling/TrustedMetadataEventPolicy.md) and its payload preserve the actual configuration. Fresh published-head CI, configured approval and native queue acceptance remain required. Branch protections and workflow permissions are unchanged.

Candidate `a6c5f1c6061b69fabb06827a24b32f465786baee` failed five first-party CodeQL findings after the Actions event policy was restored. Four traces originate in unrestricted SDK fixture path arguments, and one identifies an unchecked generated-body unpack. The [repair entry](../../Changes/Ci/Security/FusionQueueCodeqlContracts.md) and source-bound receipt retain the exact paths, original artifacts and verification. The process driver now uses fixed names and a supported-format selector, while span preparation validates exactly one body. All12 span SDK/CLI cases pass in28.51 seconds. Production path handling and CodeQL severity/threat-model/query gates remain unchanged. Fresh hosted CI/review and complete candidate acceptance remain required.
The final complete source-attribute process directory passes all9 cases in31.65 seconds, including two rejected path-input invocations that preserve fixture and outside sentinel bytes. Black, steering, Mypy and Pyright pass the repaired files. The source-bound receipt retains both process-report hashes. Native candidate CodeQL has not yet been rerun.

Task `A08c-FilletConstant` is active, owned by Codex on `codex/catalogue-fillet-builder`.
Its delivery is [PR #492](https://github.com/TryUniCAD/Kit/pull/492). Scope/dependencies/exit are recorded in
[the bounded fillet contract](../../../re/automation/Acceptance/CatalogueFillet/README.md).
The native owner measured four cases/20 archives/48 witnesses on composed source427
with eight planned owned force stops and zero graceful exits. All four decodes remain
unresolved; current-head CI/review remain required. No discovery or production boundary is claimed.
Conflict repair by Codex on `codex/pr492-main-conflict-repair-20261205` integrates main `e5da87f8278de6ef42816b4a0abce9c71fdc6137` after PR #491 merged.
The original task owner and qualification boundary remain unchanged; fresh CI, configured approval, and queue acceptance remain pending.
The [validation follow-up](../../Changes/Research/Catalogue/FilletValidationContracts.md) addresses the current C# findings without changing native qualification requirements.
After PR #468 merged at `6640bfcaf8c7f70333c3d3a7a0a31a376d1baf89`, Codex integrates that accepted main into fillet head `1629a6cb6842ad839846efa874604d310229a3bb` without rewriting either history.
Only the generated manifest conflicted; source records remain combined and planning outputs are regenerated.
The [integration record](../../Changes/Research/Catalogue/ConstantFilletAuthoring.md#continuous-programme-base-integration) retains the prior passing evidence separately from required fresh head review, CI and queue acceptance.

## A08-NativePendingContention

Owner: Codex supervisor-native-pending-lock task, 2026-12-05.
Scope: tolerate only SQLite BUSY/LOCKED in the authoring idle observer.
Dependencies: existing controller ledger and authoring supervisor; no native capture is needed.
Delivery: [PR #507](https://github.com/TryUniCAD/Kit/pull/507), branch `codex/supervisor-native-pending-lock`.
Exit condition: real concurrent-process contention and release checks, preserved non-contention errors, and current-revision remote gates.
The Windows process fixture passed; remote acceptance remains pending.
The [change entry](../../Changes/Research/Supervisor/Idle/NativePendingContention.md) records the exact verification boundary.
A08, A13 and A15 parent acceptance remain open.
Merge follow-up on 2026-12-05 preserves this task and accepted desktop, catalogue and CodeQL register entries from main. The pending-work observer retains catalogue claim membership inside its SQLite contention guard. Deterministic planning views are regenerated from combined source records. Current-head CI, configured review and native queue acceptance remain pending.

## SOLIDWORKS desktop batch trials

### A08h-CatalogueOracleWait

Status: active implementation. Owner: Codex oracle wait agent on `codex/catalogue-oracle-wait`. Scope: optional bounded cancellable same-attempt admission at the existing desktop oracle mutex, pinned input rechecks and group planning after acquisition. Dependencies: PR 480 at `7a435d6cdc624122a6a791a805a68698c6582e62`, the controller pause and resource recovery contracts, and the parent-owned exclusive native oracle. Delivery: [PR 487](https://github.com/TryUniCAD/Kit/pull/487), stacked on PR 480. Implementation source: `bc9ed43102148602b87f409850c41fb55a421f9f`; all eleven actual Windows mutex/filesystem scenarios passed in 11.27 seconds at `06f2b6623c73d1570ef6ad66f57f210e2ba3bb17`. Current-head readiness remains pending. Exit: real Windows mutex and filesystem process evidence, unchanged qualification guards, current-head CI and configured approval. Native timing and broader conversion qualification remain open. See [the change entry](../../Changes/Research/Supervisor/Catalogue/Admission/CatalogueOracleWait.md).

### A08-CATALOGUE-FAILURE-CACHE

Owner: Codex failure-cache agent, branch `codex/batched-failure-recovery`. Status: active, bounded process evidence complete. Scope: immutable two-stage research decode caching, unresolved cluster ledger and selective existing-controller replay from canonically sealed native captures. Dependencies: explicit validated integration base `e5f8533b83800f9ffaef38648a9c275c27f0fe58`, PR 475 bounded retry and the existing A03 controller/supervisor. Delivery: [PR 482](https://github.com/TryUniCAD/Kit/pull/482). Exit: actual controller/process hit, invalidation, deduplication and retained-capture refusal evidence with unchanged qualification flags, current-head CI and configured approval. Source `2f4deceff` passed schema-2 cold/warm, SDK/comparison invalidation, actual PR 476 SDK replay, custom-layout and seal refusal checks on eight retained archives. All 448 issues remain unresolved. Original store/capture hashes and nondecode job counts were unchanged. Two process suite checks passed in 48.69 seconds. Current-head CI and configured approval remain required. Native worker failure taxonomy, automatic model repair and production conversion remain open. [Process evidence](../../../re/acceptance/CatalogueFailureCache20261205/SchemaProof.json). [Change entry](../../Changes/Research/Supervisor/Catalogue/Recovery/CatalogueFailureCache.md).

### A08h-DesktopTrialFailurePrevention

Codex owns native trial failure prevention on `codex/trial-pipeline-redesign`.
This scope depends on the [programme integration revision](https://github.com/TryUniCAD/Kit/commit/28c81c8b55f8a66097140d5c39d83d046505ddeb), owned-process verification and the licensed desktop.
Delivery is [PR #523](https://github.com/TryUniCAD/Kit/pull/523), stacked on the programme integration prerequisite.
Exit requires process-boundary failure and recovery evidence, hosted CI and configured review, and a matched native comparison with owned exits.
The [reliability change](../../Changes/Research/Encoder/Desktop/DesktopTrialFailurePrevention.md) records the current boundaries and evidence.

### A08c-CatalogueGroupRecovery

Owner: Codex catalogue recovery agent, branch `codex/catalogue-group-recovery`. Status: complete for this bounded leaf. Scope: bounded per-group/per-phase infrastructure retry, failed-output retention and hash-bound verifier recapture. Dependencies: PR 474 at `367e5f2000cc506ac3871aab7e569337c2f74e9e`, its desktop ownership/admission controls, and the parent-owned exclusive native oracle. Delivery: [PR 475](https://github.com/TryUniCAD/Kit/pull/475), stacked on PR 474. Exit evidence: implementation `6981e73ec2060905b4ee0ec480a4dc477ece97a4`, seven passing real-process scenarios in 8.21 seconds, eleven canonical CD6 native revalidations including the actual RPC-recovered group with all 486 original files unchanged, and twelve CD7 native-verified publications at combined source `afe218a4acfb8d41648e53cae29eb596457fc7af`. Head `650c1bc76882811d55642bcf7a36bb57b6b061ad` passed PR CI and received the configured app's current-head [APPROVED review](https://github.com/TryUniCAD/Kit/pull/475#pullrequestreview-6198105574) with a successful native report and no findings. The [change entry](../../Changes/Research/Supervisor/Catalogue/CatalogueGroupRecovery.md) binds source and receipt hashes. CD6 remains stopped with zero programme-accepted cases; all twelve CD7 decodes remain unresolved. Wider decoding, conversion, optimal-throughput work and merge-queue acceptance remain open; the documentation-only completion record retains current-head delivery gates.

Use the [desktop batch command](../../Changes/Research/Encoder/SolidworksDesktopReaderWriterBatch.md) to time native control builds, generation, independent edit-and-reopen checks, and handle-scoped force stops on the local Windows oracle.

Use `--source-cache on` when trials decode identical input bytes in the same campaign. Use `--preparation-schedule streamed` to release each trial after both controls and both writer files are ready. The separate `--native-schedule` option controls editor and fresh-verifier overlap. [Cache measurements](../../Changes/Research/Encoder/Desktop/CampaignSourceDecodeReuse.md) · [Streamed preparation](../../Changes/Research/Encoder/Desktop/StreamedDesktopPreparation.md) · [Native scheduling results](../../Changes/Research/Encoder/Desktop/StaggeredDesktopVerification.md)

Use `--record-recovery` on the original campaign to retain the evidence needed for a selective retry. A closed partial campaign can retry eligible transient failures in a fresh output directory. Each retried trial earns new native observations and both writer receipts. [Retained groups](../../Changes/Research/Encoder/Desktop/RetainedDesktopVerificationGroups.md) · [Retry command](../../Changes/Research/Encoder/Desktop/TargetedDesktopVerificationRetries.md)

Task `A08c-ChamferAngleDistance` is active, owned by Codex on `codex/catalogue-chamfer-builder`.
Delivery is PR #495, building on merged PR #492's validated selector/seed.
The [scope, dependencies and exit](../../../re/automation/Acceptance/CatalogueChamfer/README.md)
record the written fixed-45-degree distance-only contract and held native window.
PR #240's SDK distance modes retain separate ownership. No native, decoder,
discovery or production acceptance is claimed by this new builder scope.

Delivery update: `A08c-ChamferAngleDistance` is owned by Codex in [PR #495](https://github.com/TryUniCAD/Kit/pull/495), building on merged PR #492. The actual compiler/refusal/planner/selector boundary passed 94 checks; exclusive native author/save/edit/restore/reopen/readback remains pending, so qualification-only routing and the provisional domain remain unchanged.

Evidence update: `A08c-ChamferAngleDistance`, owned by Codex in PR #495, now retains exact-source0309 research desktop proof for 4 native-verified cases, 16 archives and 40 typed witnesses; all 4 decodes remain unresolved. All 8 exits were planned owned force stops, with no graceful exits. Discovery/portable/product acceptance remains open; current-head CI and configured review are still required. [Native evidence](../../../re/automation/Acceptance/CatalogueChamfer/NativeEvidence.md).

Conflict repair: Codex on `codex/pr495-main-conflict-repair-20261205` integrates accepted main `772135f9e9e0a6d6eea59b3b7bd8a6bd536f12c2` into verified chamfer head `f2c3fd207380d74aaa493b1a40e7531af94c172f`. The scoped 34-path chamfer delta is reconciled with accepted fillet validation fixes; both histories and all research acceptance limits remain. Fresh CI, configured approval and native queue acceptance remain required.

Task claim: `A08c-SimpleHole`, owned by Codex on `codex/catalogue-simple-hole-builder`, implements the missing qualification-only typed simple-hole catalogue builder in [draft PR #498](https://github.com/TryUniCAD/Kit/pull/498), based on PR #495. Dependencies: written hole-simple, generated block/unique top-face selector, driving hole placement, pinned interop, exclusive native owner. Exit requires real compiler/refusal/compatibility and author/save/edit/restore/reopen receipts plus current CI/configured approval. The 118-degree drill-point variation, discovery and product CAD acceptance remain unfinished.

Repair update: `A08c-SimpleHole`/PR #498 remains active. Original source823 stays native_verified0/all4 rejected. The strict profile/type/explicit-body-scope repair has113 passing process checks plus a separate integer-count refusal proof. Fresh composed ed830 qualifies four bounded native cases/20 archives/48 witnesses; independent audit has zero findings and259 source pins. All20 decoder outcomes remain unresolved, eight accepted owners used planned forced exits (zero graceful), and two failed readback attempts are retained. Current-head CI/configured approval, discovery, unsupported hole variants and portable/product acceptance remain open. [Source-bound evidence](../../../re/automation/Acceptance/CatalogueSimpleHole/NativeEvidence.md).

Task claim: `A08c-InwardShell`, owner Codex on `codex/catalogue-inward-shell-builder`, adds a separate qualification-only written shell catalogue builder based on PR #498 `4ce3123081e39790a0d4ac098aeb236d9d4b3d4f`. Delivery is [draft PR #506](https://github.com/TryUniCAD/Kit/pull/506). Dependencies: generated SeedBody40×20×10, unique semantic top face, typed inward IShellFeatureData, licensed pinned interop, shared research pipeline and exclusive native owner. Proposed thickness0.5–3mm remains provisional; outward and multiple-thickness variants are explicitly unsupported. Exit requires real compiler/selector/refusal/planner compatibility and controlled author/save/edit/restore/fresh-reopen readback plus current CI/configured approval. PR #250/#255/#262 retain separate source/SDK ownership and undisclosed sealed cases are untouched. Discovery, broad shell domains, portable/product and queue acceptance remain open.

## A08c-MoveBody

Owner: Codex `/root/fix_sqlite_lock`, runner OpenAI, 2026-12-05.
Scope: qualification-only SOLIDWORKS `move-body` on `family:bodytransform:move-bodies`; one editable 40 x 20 x 10 mm SeedBody translated along +X, baseline 10 mm and written edit 15 mm.
Dependencies: frozen programme recovery source `f9b1a3c795501ab696c28af4475b58f89a80da97`, typed recipe pipeline and root-owned licensed oracle.
Delivery: separate branch `codex/catalogue-move-body-builder`; publication base and delivery PR pending parent integration selection.
External resource: root coordinates the sole native oracle; this builder agent never launches CAD.
Exit: real compile/refusal/planner process checks and independently measured creation, driving edit, restore and fresh reopen with healthy controls; scope-specific revision pins and receipts retained.
Status: process-verified candidate awaiting root-owned native qualification. Shared process compatibility passed 158 checks in 214.56 seconds; the final strict native-entrypoint guard passed three compile-only/selector checks in 8.72 seconds. Runtime and proof hashes are recorded in `re/automation/Acceptance/CatalogueMoveBody/ProcessProof.json`. No native measurement or product acceptance is claimed.
Rotation, copying, other translation axes, portable semantics, writing and complete parent acceptance remain unfinished.

Delivery integration: `codex/catalogue-move-body-delivery` applies only this task onto its existing remote dependency. Original measured source and process receipts remain distinct from delivery source. Current delivery checks/publication/review remain pending.

The full delivery task/scope metadata is retained in `re/automation/Acceptance/CatalogueMoveBody/DeliveryTask.json`; the planning cross-link is concise to remain fully reviewable under the unchanged per-source size guard. Delivery is PR509.

## A08c-ScaleBody

Owner: Stephen316 / Codex `/root/resume_native/diagnose_cf3_native`, runner OpenAI, 2026-12-05.
Status: checking. Measured source8e verified four native scale controls; all four decodes remain unresolved. Draft PR512 is published. Current-head CI, configured actual approval and project synchronization remain pending.
Scope: qualification-only uniform origin scale of generated 40 x 20 x 10 mm SeedBody. Four factor controls are 1.25, 2, 2.375 inch and 3, with independent edits, restoration and fresh owner reopen. Nonuniform scaling and other origins remain unsupported.
Dependencies: published PR509 at `4acbf49b88947667327976f9784ec179d3464f54`, existing typed block/recipe/native-comparison code, and the parent-owned licensed oracle. No new unimplemented task prerequisite is inferred beyond the supplied base. Delivery ancestry and external-resource requirements remain explicit in the full task record.
Delivery: branch `codex/catalogue-scale-body-delivery`, [draft PR512](https://github.com/TryUniCAD/Kit/pull/512). The frozen original967 rejection and native8e producer remain immutable. No earlier blocked shell publication was retried.
Exit: revision-bound native creation/scope/factor edits/restoration/fresh saved reopen with healthy controls, process refusal/compatibility evidence, current delivery CI and configured actual approval. Merge-group acceptance and portable conversion remain separate.
Evidence: native8e verified 4 controls, 15 archives, 38 measurements and 273 pins; 8 planned forced owners, 0 graceful, 9 total exited. Raw selection0/[] remains intact, with independent actual rollback identity. Original967 still has 0 native verifications. Narrow delivery process selection passed 11 checks in 63.80 seconds; no new native qualification of that delivery revision is claimed.

| ID             | Deliverable                        | Status   | Owner      | Depends on                                                            | Exit criterion                                                                                    |
| -------------- | ---------------------------------- | -------- | ---------- | --------------------------------------------------------------------- | ------------------------------------------------------------------------------------------------- |
| A08c-ScaleBody | Uniform origin scale qualification | checking | Stephen316 | PR509 delivery ancestry; typed pipeline available; parent owns oracle | Native8e evidence plus current delivery process/CI/review gates; portable acceptance remains open |

[Native evidence](../../../re/automation/Acceptance/CatalogueScaleBody/NativeEvidence.md) and [full task/dependency metadata](../../../re/automation/Acceptance/CatalogueScaleBody/DeliveryTask.json).

## A08c-NeutralDraft

Owner Stephen316 / Codex /root/resume_native; checking in [draft PR517](https://github.com/TryUniCAD/Kit/pull/517) on codex/catalogue-neutral-draft-delivery, dependent on PR512 and the exclusive parent-owned native oracle. Scope: qualification-only inward bottom-neutral draft of the generated block. Four retained controls/15 archives pass source-bound corrected verification; original failure remains immutable. Controller import, SDK decode, current delivery CI/configured approval and portable acceptance remain open. [Full scope, dependency, delivery and exit record](../../../re/automation/Acceptance/CatalogueNeutralDraft/DeliveryTask.json); [measured evidence](../../../re/automation/Acceptance/CatalogueNeutralDraft/NativeEvidence.md).

| ID                | Deliverable                   | Status   | Owner      | Depends on                           | Exit criterion                                                                 |
| ----------------- | ----------------------------- | -------- | ---------- | ------------------------------------ | ------------------------------------------------------------------------------ |
| A08c-NeutralDraft | Inward neutral draft controls | checking | Stephen316 | PR512; typed pipeline; parent oracle | Source-bound recovery plus current CI/review; portable acceptance remains open |

## A08c-MirrorBody

Owner Stephen316 / Codex /root/resume_native; active on codex/catalogue-mirror-body-builder, based on PR517 cb9fbb1. Scope is qualification-only unmerged body mirror of the generated block about YZ. Written baseline40x20x10 and its driving seed-width edit require two measured bodies, exact source/plane identity and reflection, healthy controls and fresh saved readback. Merge-result and feature-mirror variants remain unsupported. The parent owns the sole native oracle. Four pinned controls passed native verification (15 archives, 38 geometry observations, eight observed owned exits); all four decoding outcomes remain unresolved. Public delivery compiler and canonical case equivalence checks passed; CI/configured approval and portable acceptance remain pending; [full claim, dependencies and exit](../../../re/automation/Acceptance/CatalogueMirrorBody/Task.json).

## A08c-CatalogueIntegration

Owner: Codex `integration_builder`, model `gpt-6.1-sol`, 2026-12-05.
Scope: consolidate PRs #495, #498, #506, #509, #512, #517, #520 and #521 without closing their original records.
Delivery: [draft PR #530](https://github.com/TryUniCAD/Kit/pull/530), branch `codex/catalogue-builder-integration`, to `main`.
Dependencies: main `3dda0a44c5cda9dd731fa678c80cfecea1d98c85`, the eight exact source heads in the [change entry](../../Changes/Research/Builders/CatalogueBuilderIntegration.md), and existing research process tooling.
Status: checking. Historical source-bound evidence remains immutable; this integration has no native recapture or product acceptance.
Exit: complete selected-content inclusion, preserved prerequisite fixes, process compatibility, current-head CI and actual configured approval, then native merge-queue acceptance.
The native oracle is unused. Discovery, unresolved decoding, broader feature modes and portable conversion remain unfinished.
The [proof](../../../re/automation/Acceptance/CatalogueBuilderIntegration/IntegrationProof.json) maps every source PR and retained evidence hash.

| ID                        | Deliverable                         | Status   | Owner | Depends on                          | Exit criterion                                                    |
| ------------------------- | ----------------------------------- | -------- | ----- | ----------------------------------- | ----------------------------------------------------------------- |
| A08c-CatalogueIntegration | Combined bounded catalogue builders | checking | Codex | Eight source heads and current main | Complete scoped inclusion; process CI review and queue acceptance |

Integration update: `A08c-CatalogueIntegration` remains checking in [PR #530](https://github.com/TryUniCAD/Kit/pull/530).
The parent coordinator closed all eight originals unmerged after verifying their source inclusion; branches and historical evidence remain retained.
Current delivery adds the explicit source repairs in the [C# repair receipt](../../../re/automation/Acceptance/CatalogueBuilderIntegration/Ci/CsharpRepair.json).
Fresh CI, actual configured current-head approval and native merge-group acceptance remain required; no merged or native-qualified outcome is claimed.

## A04-MidplaneTermination: established midplane projection

Task `A04-MidplaneTermination` is complete at its bounded reader scope, owned by Codex on
`codex/solidworks-catalogue-gap-repair`.
Scope: normalize the established extrusion termination code 6 as `mid_plane`
and retain symmetric intent in the public reader and operation attributes.
Dependencies: the existing native end-condition map and two independent
fresh-process catalogue captures from 2026-12-04.
Delivery is [PR #469](https://github.com/TryUniCAD/Kit/pull/469).
The bounded exit requires source-bound held-out comparisons, public-reader
integration coverage, current-revision CI and configured review.
Sixteen native archive observations match the candidate termination and depth.
The four archived integration cases pass with the candidate source path.
The baseline reports `native:6` and `symmetric: false` for all sixteen.
See the [change entry](../../Changes/Solidworks/Inspection/Parts/SolidworksMidplaneTermination.md)
and [research evidence](../../../re/solidworks/CatalogueEndModes/README.md).
Full portable semantics, independent acceptance wiring, and native target
conversion remain open. No production writer boundary changes.
The [midplane family project item](https://github.com/orgs/TryUniCAD/projects/1?pane=issue&itemId=PVTI_lADOFJcHKs4BtfoKzhMcXs4)
remains owned by the existing CadCampaign20261204 agent.
The separate reader child is [in progress](https://github.com/orgs/TryUniCAD/projects/1?pane=issue&itemId=PVTI_lADOFJcHKs4BtfoKzhOhlFU).

The separate reader child is [complete at bounded scope](https://github.com/orgs/TryUniCAD/projects/1?pane=issue&itemId=PVTI_lADOFJcHKs4BtfoKzhOhlFU).

Completion evidence: source `475863acce58a3da862291cf2bb52e046179f1f4` passed all applicable PR checks and configured approval [6194893830](https://github.com/TryUniCAD/Kit/pull/469#pullrequestreview-6194893830).
The PR remains open; final documentation-head CI and review precede project closure. Queue acceptance remains deferred.

## SOLIDWORKS desktop batch trials

## A04-CatalogueNativeEvidence — bound catalogue source observations

Codex `/root/fix_native_evidence_binding` owns the bounded research transport repair on `codex/native-capture-evidence-binding`.
Status is complete at the bounded evidence-transport scope; delivery is [PR #471](https://github.com/TryUniCAD/Kit/pull/471).
Dependencies are the accepted native capture receipt, published report, selected bundle and source hashes.
The root task owns the desktop oracle; this child performs offline replay only.
Project item `PVTI_lADOFJcHKs4BtfoKzhOh_zs` records this bounded child with the assigned agent and OpenAI runner.
Scope: stage the report, bind case and archive identities, expose bounded name/depth comparisons and retain every unproven acceptance requirement.
The exit requires revision-bound real worker process coverage, fresh capture artifact replay, current PR CI and configured review.
The [change entry](../../Changes/Research/Readers/Catalogue/CatalogueNativeEvidenceBinding.md) and [evidence record](../../../re/solidworks/CatalogueEvidence/Findings.md) retain the limits.
B02–B05 and all unsupported native semantics remain open; no production support boundary changes.

The source-fingerprinted replay covers 24 bundles and 223 archives, preserving all discrepancies and qualification gaps.
Source `e87ffc717d1a39bd720fd67977883f240fa8e178` passed all applicable PR checks and configured approval [6195371472](https://github.com/TryUniCAD/Kit/pull/471#pullrequestreview-6195371472).
The PR remains open; final documentation-head CI and review precede project closure. Queue acceptance remains deferred.

### A08h-CatalogueOfflineReplay

Codex `/root/replay` owns the offline SOLIDWORKS catalogue replay on `codex/catalogue-offline-replay`.
Status is active in project item `PVTI_lADOFJcHKs4BtfoKzhOmFSc`.
Replay runs offline through the existing public reader and needs no vendor oracle.
It depends on [catalogue native evidence binding](https://github.com/TryUniCAD/Kit/pull/471).
The scope is replay of independently verified archives and their pinned native reports through the public decoder.
The exit requires a retained-corpus replay, CLI refusals for changed or non-independent evidence, and current PR checks and review.
Candidate `e88b967500c88d7352facb1a8bb6c5a4767d025f` replayed all 62 cases and 570 archives in 97.676 seconds at the CLI boundary.
Every replay retained its previously unresolved status, original document digest and bound independent native observation.
Delivery is [PR #484](https://github.com/TryUniCAD/Kit/pull/484).
See the [offline replay change](../../Changes/Research/Readers/Catalogue/CatalogueOfflineReplay.md).

### A04-ExtrusionPrimaryConsumption

Owner: Codex `codex/native-depth-mismatch`; status complete at bounded consumption scope; delivery [PR #472](https://github.com/TryUniCAD/Kit/pull/472).
Dependencies: accepted source captures, PR #471 evidence binding and public SDK.
Scope: use the existing primary bound length consistently for extrusion depth
and native-copy offsets. Exit: source-fingerprinted worker replay, public-reader
regressions, current PR CI and configured review. The 223-source replay repairs
24 scalar mismatches; no complete semantic ownership or conversion acceptance is
claimed. [Evidence](../../../re/solidworks/DepthPrimary/Findings.md).

Source `d46d3a1f89e4ef9be16467a118e569d6fd96f292` passed all applicable PR checks and configured approval [6195673795](https://github.com/TryUniCAD/Kit/pull/472#pullrequestreview-6195673795).
The replay matches all 96 measured depths while retaining unproven general ownership and conversion requirements.
The PR remains open; final documentation-head CI and review precede project closure. Queue acceptance remains deferred.

## SOLIDWORKS desktop batch trials

## A08-CATALOGUE-DESKTOP-BATCHING

Owner: Codex catalogue native batching agent, branch `codex/catalogue-native-batching`.
Scope: opt-in owned desktop scheduling inside actual SOLIDWORKS catalogue authoring and independent fresh verification. Dependencies: PR 466 desktop capacity/ownership tools, PR 468 programme routing, existing typed catalogue recipes and the parent-owned exclusive licensed oracle. Delivery: [PR 474](https://github.com/TryUniCAD/Kit/pull/474), retargeted to main after PR 468 merged. Main-retarget maintenance: Codex `/root/repair_review_context` on `codex/merge-repair-pr474-main` integrates accepted base `3dda0a44c5cda9dd731fa678c80cfecea1d98c85` into head `2a6a14f37e50657d94acbd2228f18306e6213619`. Accepted PR 468 source `65dde6f02f5363c7f5833e55358e0cb518ac2953` and squash `6640bfcaf8c7f70333c3d3a7a0a31a376d1baf89` have identical trees; the 31-path catalogue delta retains its existing scope. The fresh C# scan on `1f1c0d5b1b111bf9b8ae0a05585d7cd8f12856d2` reported one unresolved-vendor-type cast finding; its retained SARIF identifies executed query pack 1.9.1 despite the declared 1.9.2 suite. The follow-up names the API's documented object return before retaining the required interface conversion; fresh scanning remains pending, with no rule suppression or native acceptance claim. Both owning registers and current recipe guards are preserved; generated views are rebuilt. No native oracle or local unit test was run. Conflict maintenance owner: T3 Code Codex /root on `fix/pr474-conflicts-20261205`, integrating parent `b181a90394c8e73e124e8c7ae34ae5d25e7fd02f`; generated sources reconciled and cancellation propagation repaired. Native project synchronization remains unavailable without `read:project`. Exit: identical-case complete catalogue measurements with source/hash/report receipts, current-head CI and configured review. Python/C# compilation is static evidence only; native sampling and throughput remain unverified. No broader A08, recipe qualification or conversion acceptance is closed.

## A08-CATALOGUE-PHASE-COORDINATION

Task `A08-CATALOGUE-PHASE-COORDINATION` is complete at its bounded scheduling scope.
Owner: Stephen316 through Codex on `codex/catalogue-phase-coordination`.
Dependencies: PR #474 desktop admission and PR #475 group recovery.
Delivery is [PR #479](https://github.com/TryUniCAD/Kit/pull/479).
Scope: atomic verifier intent, bounded verifier priority, author opportunities, cancellation, retry and changed-baseline recapture.
The exit requires real process ordering, native qualification, matched-case timing/resource evidence, current PR CI and configured review.
Six actual Windows peer-process scenarios pass. CD7 records four author and four verifier grants, seven bounded waits and no remaining intents.
Combined source `afe218a4acfb8d41648e53cae29eb596457fc7af` completes all 12 fresh-native samples and 106 archives in 740.32137 seconds.
The matched ceiling-one reference completes the same 12 cases and 106 archives in 840.1841254 seconds.
Its source `e5f8533b83800f9ffaef38648a9c275c27f0fe58` adds diagnostic cleanup only; case grouping and reader semantics are unchanged.
Both commands retain unresolved decodes, blocked outcomes, confirmed owned exits and zero supervisor failures.
One observation per configuration establishes neither an isolated priority speedup nor a median, optimum or automatic default.
The [change entry](../../Changes/Research/Supervisor/Catalogue/Scheduling/CatalogueReadyPhaseCoordination.md) records exact receipts and limitations.
Source `626a0c0cedec2c41d7f438d37cec6fb937d9d1f8` passed applicable PR checks and configured approval [6198338779](https://github.com/TryUniCAD/Kit/pull/479#pullrequestreview-6198338779).
The PR remains open; final documentation-head CI and review precede project closure. Queue acceptance remains deferred.
Broad PR #474 optimization, default integration, portable semantics and native conversion acceptance remain open.

Scope: opt-in owned desktop scheduling inside actual SOLIDWORKS catalogue authoring and independent fresh verification. Dependencies: PR 466 desktop capacity/ownership tools, PR 468 programme routing, existing typed catalogue recipes and the parent-owned exclusive licensed oracle. Delivery: [PR 474](https://github.com/TryUniCAD/Kit/pull/474), stacked on PR 468. Exit: identical-case complete catalogue measurements with source/hash/report receipts, current-head CI and configured review. Python/C# compilation is static evidence only; native sampling and throughput remain unverified. No broader A08, recipe qualification or conversion acceptance is closed.

## A08-CATALOGUE-PHASE-COORDINATION

Status: active. Owner: Codex catalogue phase-coordination agent on `codex/catalogue-phase-coordination`. Scope: bounded ready-phase handoff inside staggered catalogue capture, without changing resource or native acceptance guards. Dependencies: PR 474 and PR 475, with the parent retaining exclusive licensed oracle ownership. Delivery: separate scoped stacked PR, pending publication. Exit: meaningful owned-process ordering checks, current-head CI and configured review, then complete matched-case native timing. Six real controlled-process checks passed without CAD, including verifier retry and recapture; native qualification and any throughput benefit remain unverified. Shared resource profiles and parked prewarming are deferred.

## A08-CATALOGUE-COMMIT-EXPERIMENT

Status: active. Owner: Codex catalogue memory-experiment agent on `codex/catalogue-commit-margin`. Scope: explicitly enabled learned commit margin of 1.10 after three successful same-bucket samples, cumulative observed peaks, held-process commit caps, owned pressure cleanup and conservative group retry. Dependencies: PR 474, PR 475, PR 479 and exclusive native oracle handoff from the parent; current two GiB pagefile is unchanged. Delivery: [PR 480](https://github.com/TryUniCAD/Kit/pull/480). Exit: real Windows owned-process limit/pressure/default compatibility evidence, current-head CI and configured review, then complete identical-case native timing including failures and cleanup. Three expanded process checks passed without CAD in 6.86 seconds; native experiment and throughput benefit remain unverified. RSS/default/generic admission and all qualification guards remain conservative. See [the experiment entry](../../Changes/Research/Supervisor/Catalogue/Scheduling/CatalogueLearnedCommitExperiment.md).

## A08-CATALOGUE-RETRY-BACKOFF

Status: active. Owner: Codex native-resume agent `/root/resume_native` on `codex/catalogue-retry-backoff`. Scope: route confirmed owned catalogue infrastructure failures through the existing capacity retry cooldown and counters, preserving failure kinds, phase identity, three-attempt group limits, source pins and fresh verification. Dependency: PR 480 and existing catalogue recovery. Delivery: [PR 488](https://github.com/TryUniCAD/Kit/pull/488), stacked on PR 480. Project item: `PVTI_lADOFJcHKs4BtfoKzhOmsPE`, In Progress, assigned to `Stephen316`. Exit: real Windows process-boundary cooldown, counters and ownership checks, current-head CI and configured review. Native crash and registration root causes remain unproven; fresh native measurement remains separate. The other chat owns the licensed oracle during this repair. The real Windows controlled-process proof passed in 4.74 seconds without CAD; [source hashes and boundaries](../../../re/automation/Acceptance/CatalogueRetryBackoff20261205/ProcessProof.json) are retained.

| Child ID  | Deliverable                       | Status   | Owner                                   | Exit condition                                                                                 |
| --------- | --------------------------------- | -------- | --------------------------------------- | ---------------------------------------------------------------------------------------------- |
| A08-Retry | Catalogue retry admission backoff | checking | Stephen316; Codex `/root/resume_native` | Controlled process proof, current-head CI and configured review; native cause remains unproven |

The bounded planning alias `A08-Retry` refers to `A08-CATALOGUE-RETRY-BACKOFF`.
The owning register retains its complete scope and project identity.

The desktop batch parent retains this historical verification summary, moved from its duplicate planning field to stay within the fixed reviewer budget:

`147.7/h (24/24), 48/64 retained, 4/4 retry; re/automation/Acceptance/DesktopReaderWriter20261204`

These generated-part figures are separate from catalogue timings.

## A08-CATALOGUE-OPEN-LOG

Status: checking. Owner: Codex `/root/resume_native`, account `Stephen316`, branch `codex/catalogue-open-telemetry`.
Scope: serialize complete shared native open-attempt telemetry records across owned processes with a bounded path-specific mutex.
Dependency: PR 488 and existing native capture ownership. Delivery: [PR 490](https://github.com/TryUniCAD/Kit/pull/490), stacked on PR 488. Project item: `PVTI_lADOFJcHKs4BtfoKzhOnD_g`, In Progress, assigned to `Stephen316`.
Exit: real concurrent-process line conservation, per-writer order and surfaced external-lock failures, current-head CI and configured review.
Live capture stays pinned to its original source. No native crash prevention or conversion qualification is claimed.
This repairs telemetry within the existing part-document research scope linked to `A08-Retry`; it adds no CAD feature scope.

| Child ID    | Deliverable                                | Status | Owner                                   | Exit condition                                                                         |
| ----------- | ------------------------------------------ | ------ | --------------------------------------- | -------------------------------------------------------------------------------------- |
| A08-OpenLog | Shared open-attempt append synchronization | active | Stephen316; Codex `/root/resume_native` | Concurrent process line conservation, explicit failure evidence, current CI and review |

The whole-source compiled Windows process proof passed in 22.39 seconds without CAD.
Eight concurrent writers conserved 640 records and their per-writer order. External locks and combined operation/logging failures remained explicit.
The proof refused an unchanged incomplete trailing record. [Exact source hashes and checked boundaries](../../../re/automation/Acceptance/CatalogueOpenLog20261205/ProcessProof.json) are retained.

## A08-CATALOGUE-LIFECYCLE-INTEGRATION

Task `A08-CATALOGUE-LIFECYCLE-INTEGRATION` is active. Owner: Codex `/root/repair_review_context` on `codex/catalogue-lifecycle-integration-20261205`.
Scope: one coherent delivery of retained catalogue groups, bounded recovery, phase coordination, experimental commit margins, sealed checkpoints, oracle admission, retry backoff and primary-failure/open telemetry from PRs #474, #475, #478, #479, #480, #483, #487, #488, #489 and #490. Dependencies: accepted PRs #466 and #468, existing typed recipes, source-pinned evidence, shared candidate acceptance and the separately owned licensed oracle. The original task owners, source revisions and evidence obligations remain intact. The user authorizes closing an original PR as superseded only after its complete selected source scope is verified in the published replacement; branches and worktrees remain intact.
The [source union](../../../re/automation/Acceptance/CatalogueLifecycleIntegration20261205/SourceUnion.json) pins every original base/head range against main `3dda0a44c5cda9dd731fa678c80cfecea1d98c85`. PRs #484, #485 and #486 remain separate because unmerged #471, #481 and #473 are prerequisites. The builder stack remains separate.
Delivery: [PR #529](https://github.com/TryUniCAD/Kit/pull/529), initially published at `9508bc8fbe3b89f609bb9e2e02e7559cbe03e550`. The `9cf50c4b3fcb9e9b6ab10e1cf30ed6ea9bf917d0` C# scan reported three generic cleanup catches and fixed-name telemetry path composition. The scoped follow-up bounds ordinary cleanup recovery to explicit native, validation and filesystem errors while preserving primary/secondary evidence and lets unexpected failures propagate; normalized root plus fixed-name telemetry keeps its existing mutex and append contract. No scanner gate changes; fresh exact-head checks and review remain required. Configured review `6206673723` identified retention-aware close in the failed-open telemetry callback. The failure-only open helper now directly closes the exact owned document, verifies restored count/path absence and updates the retained roster; rejected open attempts use the same path. Known primary/cleanup failures remain separately retained. Native cleanup acceptance is unmeasured on the combined revision. Follow-up advisory `6206839880` identified loss of the cleanup cause when telemetry also failed; the combined error is now retained in the outer operation state before throwing. The complete eight-writer/640-record process proof also verifies all three failure causes and no double cleanup, passing in 15.2768711 seconds without CAD. Fresh exact-head CI and actual approval remain required. Exit: coherent source union, exact-head PR CI and configured approval, followed by complete merge-queue acceptance. No native oracle or local unit test ran during assembly. Historical measurements qualify only their original revisions. Current native, throughput, portable semantic and conversion acceptance remain open. Native project synchronization remains unavailable without `read:project`.

Conflict repair update: `A08c-CatalogueIntegration`, owned by Codex `/root/integration_builder`, integrates accepted lifecycle main `679457827236f2ed79ebfb46614cc16e20149c8f` into prior builder head `de1354da96625964b64f925b3a9d98b4c100697a` for [PR #530](https://github.com/TryUniCAD/Kit/pull/530).
All eight source heads and historical evidence remain retained.
Four complete compiler checks and two lifecycle/telemetry process checks passed without CAD startup; [exact proof](../../../re/automation/Acceptance/CatalogueBuilderIntegration/MainConflictIntegration.json).
Native project item `PVTI_lADOFJcHKs4BtfoKzhOzIEI` is In Progress, assigned to `Stephen316`, with Agent and OpenAI Runner read back.
Status remains checking until fresh exact-head CI, actual configured approval and native queue acceptance pass.

Queue repair update: `A08c-CatalogueIntegration` remains checking in [PR #530](https://github.com/TryUniCAD/Kit/pull/530) after candidate `84f95d95b3ef699e1a7ee7b41bc14e82c7674224` failed Windows shard 8 on the stale disabled-campaign fixture count.
The scoped correction verifies the complete independent alias grouping and absence of execution, native verification, builder jobs and model spend; production behavior and queue gates remain unchanged.
The [repair evidence](../../../re/automation/Acceptance/CatalogueBuilderIntegration/DisabledModeRepair.json) records process results and revision pins; exact-head CI, actual configured approval and native candidate acceptance remain the exit condition.

Written-campaign repair: `A08c-CatalogueIntegration` remains checking in [PR #530](https://github.com/TryUniCAD/Kit/pull/530) after candidate `4cb5b03f891c133974df945d94572e144031e03a` failed the same stale fixture count on Linux shard 10 and Windows shard 6. The independent exact recipe roster now complements alias-group verification while preserving repetition and fingerprint checks. The [campaign receipt](../../../re/automation/Acceptance/CatalogueBuilderIntegration/CampaignCoverageRepair.json) records the source and process evidence. Scope, owner, dependencies and fresh CI/review/native queue exit conditions remain unchanged.

Temporary-checkout repair: `A08c-CatalogueIntegration` remains checking in [PR #530](https://github.com/TryUniCAD/Kit/pull/530) after candidate `d34e07793437c1545c5095890722eb6611b8f38c` encountered an accepted-base admission fixture teardown race. Clone-local automatic maintenance controls preserve all refusal and cleanup checks; [process evidence](../../../re/automation/Acceptance/CatalogueBuilderIntegration/FusionTeardownRepair.json) records seven passing cases and a forced-host Git control. Owner, selected builder scope, dependencies and fresh CI/review/native queue exit conditions remain unchanged.

### A08-ProgrammeRecoveryComposition

Owner: Codex failure-cache integration worker on `codex/programme-cache-delivery`.
Status: bounded runtime/process evidence complete; integration publication active.
Scope: compose the frozen `bdc44435` programme with the bounded PR 482, 488, 489 and 490 runtime repairs.
Dependencies: those exact source deliveries, the existing SDK/shared fixes and the single native-oracle owner.
Delivery: [PR 493](https://github.com/TryUniCAD/Kit/pull/493) from `codex/programme-cache-delivery`, with each implementation retained in its own source PR.
Exit: unchanged SDK/CLI and checkpoint behavior, canonical sealed-reader replay, source invalidation and real process proof on the composed revision.
A fresh native plan and independent native acceptance remain required before broader qualification.
[Composition entry](../../Changes/Research/Supervisor/Catalogue/Recovery/CatalogueProgrammeRecoveryComposition.md).

The frozen runtime `45c43f58d` passed current, recovered and legacy controller replay without changing original evidence.
The integration retains all unresolved flags and adds corpus-gated process coverage to the complete suite.
Current-head CI and configured approval remain required.

### A08c-FilletQualification

Owner: Codex `/root/resume_native` on `codex/programme-fillet-qualification`.
Status: checking; four research-native controls passed at source427, current delivery CI/review pending.
Scope: narrow composition of recovery candidate45 and PR492's constant-radius fillet builder, followed by four fresh qualification cases only.
Dependencies: PR482, PR488, PR489, PR490, PR492, the proven recovery candidate, the written fillet/block recipe and the exclusive licensed oracle.
Delivery: [PR494](https://github.com/TryUniCAD/Kit/pull/494), stacked on PR493, with immutable source427 audit and independently repaired delivery source; no merge authorization.
Exit: clean source-bound composition, unchanged shared recovery behavior, compiler/selector boundary proof, exact four-case input and host pins, controlled edit/fresh reopen/readback evidence and current-revision CI/configured review. Discovery promotion and broader CAD acceptance remain unfinished.
[Composition entry](../../Changes/Research/Catalogue/FilletQualificationComposition.md).

## A08-FinalProgrammeCandidate

Owner: Stephen316; Codex /root/resume_cache on `codex/programme-final-runtime`.
Status: bounded process proof complete; current-head publication gates active.
Scope: approved PR494 integration plus approved PR491/492 reserved-mode classifier, retaining shared capture, SDK and CLI bytes.
Dependencies: PR490 `00d5266314fc23f8184f90aae3d8639aab7395ba`, PR491 `d6ff475e69ce40e82c82d4dafaf6a6208da764b0`, PR492 `f91ee72f2e2eb3576ee28957d1f320ac93016c0b`, PR493 `c54f59fb1284ace8f0d90cd2e286c69a15a09be8`, PR494 `6008e242c0d3276163e62414de4a8e6eaccc76e0`.
Delivery: [PR496](https://github.com/TryUniCAD/Kit/pull/496).
Exit: clean explicitly rooted installed CLI source, planning/holdout safety, strict old-source refusal, immutable retained-fillet reader replay and current-head CI/configured approval before native-owner handoff for future new cases.
Evidence: executed source `4c227cb0796aa022902766aead8187e03cbe72da`; installed CLI28.3657s; twelve planning checks53.14s; full controller proof178.1993s retains five archives/290 unresolved issues and original hashes/nondecode counts.
Historical45/427, D trial source and old plans remain immutable. No settled62 cases repeat, promotion or native/conversion acceptance is claimed.
[Change entry](../../Changes/Research/Supervisor/Catalogue/Recovery/FinalProgrammeCandidate.md).

## A10-CatalogueGapReplay

Codex owns this active scope on `feat/solidworks-codex-gap-replay`.
Group unresolved SOLIDWORKS reader findings for an explicitly enabled Codex repair request.
Replay the resulting candidate on the corresponding retained files before another native batch.
Dependencies are the catalogue programme, sealed capture and decoder receipts, and the pinned offline codec qualification image.
No native host reservation is assigned.

Delivery is [PR #522](https://github.com/TryUniCAD/Kit/pull/522).
Exit requires process evidence of grouped requests, saved-file replay, durable resume and native admission order.
The current delivery revision must pass applicable CI and configured review.
See the [change entry](../../Changes/Research/Readers/Catalogue/CatalogueCodexGapReplay.md) and [project claim](https://github.com/orgs/TryUniCAD/projects/1).

Codex owns the unattended follow-up on `codex/solidworks-auto-repair`, dependent on PR #522. Its exit requires a standing host profile to admit the old saved cases before a new native chunk, preserve authorized calls on resume and qualify proposed changes in the pinned Linux runtime. See [unattended catalogue repair](../../Changes/Research/Readers/Catalogue/UnattendedCatalogueRepairs.md).

Codex owns the [saved failure comparisons](../../Changes/Research/Readers/Catalogue/SavedFailureComparisons.md) follow-up on `codex/solidworks-failure-details`, delivered in [PR #526](https://github.com/TryUniCAD/Kit/pull/526) and dependent on [PR #524](https://github.com/TryUniCAD/Kit/pull/524). Its exit requires exact saved expectations, actuals, recorded provider routing, and replay evidence for the same field.

Codex owns A10-CatalogueReplaySpeed, delivered in [PR #527](https://github.com/TryUniCAD/Kit/pull/527) on codex/solidworks-replay-speed, dependent on [PR #526](https://github.com/TryUniCAD/Kit/pull/526). The scope is shared baseline caching, batched isolated replay, early refutation and two-worker repair scheduling with the existing budget. Exit requires real process evidence of baseline reuse, one proposal container, early rejection and durable call limits. See [cached batch replay](../../Changes/Research/Readers/Catalogue/CachedBatchReplay.md).

Use `--record-recovery` on the original campaign to retain the evidence needed for a selective retry. A closed partial campaign can retry eligible transient failures in a fresh output directory. Each retried trial earns new native observations and both writer receipts. [Retained groups](../../Changes/Research/Encoder/Desktop/RetainedDesktopVerificationGroups.md) · [Retry command](../../Changes/Research/Encoder/Desktop/TargetedDesktopVerificationRetries.md)

## A08-DecoderRootCauses

Owner: Stephen316; Codex /root/resume_cache on `codex/catalogue-decoder-root-causes`.
Status: final conservative shared-boundary proof passed; publication gates active.
Scope: preserved catalogue root-cause census and removal of manufactured absent termination metadata for chamfer operations only.
Dependencies: approved PR496 `024a053702ec3cbeb8a2f10a6baa28fef8f81148`, existing research pipeline, immutable accepted native source evidence and coordination with active PR476.
Delivery: [PR497](https://github.com/TryUniCAD/Kit/pull/497).
Exit: actual SDK/archive before-after controls, genuine unknown-code and required extrusion evidence preserved, all other unresolved findings retained, complete-suite process coverage, current-head CI/configured approval.
No native oracle is used. Historical source roots, plans, stores and captures remain immutable. Broader source semantics and conversion acceptance remain unfinished.
Evidence: 606-archive census; 38 authenticated SDK controls, 16 bounded repairs and 22 identical controls; shared suite passed in 63.57 pytest-reported seconds on `2653059c3939d03c0bc05d89f06f26617592a7bc`. All other findings and original store hashes are retained.

### A08c-ChamferQualification

Owner: Codex `/root/resume_native`, branch `codex/programme-chamfer-qualification`.
Status: checking; source0309 passed four bounded research-native controls, all four decoder outcomes remain unresolved.
Scope: process-proven recovery/fillet runtime plus PR495's bounded angle-distance chamfer, with four fresh qualification cases only.
Dependencies: PR495 builder, PR496 final programme runtime, PR492 fillet, written block/chamfer recipes and exclusive licensed oracle coordination.
Delivery: [PR499](https://github.com/TryUniCAD/Kit/pull/499); administrator-authorized stack merge remains subject to current-head review, CI and queue acceptance.
Conflict repair: jdharcourt, Codex `/root`, branch `fix/pr499-conflicts-20261205`, integrates programme stack base `28c81c8b55f8a66097140d5c39d83d046505ddeb` while preserving the recorded native source and process-proof paths. Native project ownership/status synchronization is pending project access.
CI repair: current candidate changes three historical native source pins for equivalent finite-value comparisons, dictionary retrieval and short-circuit logic; CodeqlRepair.json retains exact before/after hashes. Native source0309 receipts remain historical, no new native acceptance is claimed, and current-head compiler/process checks, CodeQL, review and queue acceptance remain pending.
Exit: clean exact source and four-case/host pins, meaningful composed process checks, zero old-case overlap, controlled typed edit/restore/fresh-reopen and independent moments, honest unresolved flags, current-revision CI and configured review. Discovery and portable conversion remain unfinished.
[Composition entry](../../Changes/Research/Catalogue/ChamferQualificationComposition.md).

### A08c-ChamferSemanticControls

Owner: Codex /root/chamfer_semantics, branch codex/chamfer-semantic-controls
Status: blocked capture extension; bounded eleven-slot preparation only, no native execution
Scope: alternate-angle and chamfer-mode research controls for the demonstrated equal-distance projection mismatch
Dependencies: A08c-ChamferQualification, reviewed compiler/native/readback/moment extensions and parent-coordinated exclusive desktop access
Delivery: [PR #500](https://github.com/TryUniCAD/Kit/pull/500), stacked on PR #499; native preparation remains blocked
Exit: executable reviewed cases, healthy retained controls, exact-source author/edit/restore/reopen receipts and loader-backed deterministic held-out comparison
[Preparation and explicit gaps](../../../re/automation/Acceptance/ChamferSemanticControls/README.md); [change entry](../../Changes/Research/Catalogue/ChamferSemanticControlPreparation.md)

## A08-SimpleHoleDecoder

Owner: Stephen316; Codex /root/resume_cache on `codex/simple-hole-decoder`.
Status: bounded diagnostic passed; decoder fixes remain unproven and publication gates active.
Scope: group preserved simple-hole unresolved findings without native recapture or ambiguity relaxation.
Dependencies: approved PR497 `fef053f7d7ff3f09fb457c9d734ae4b937fe6042`, immutable retest source `ed83013c87bf275976ed322ebdebd0b246dad37e`, PR498 native qualification and existing artifact/SDK pipeline.
Delivery: [PR505](https://github.com/TryUniCAD/Kit/pull/505).
Exit: revision-bound grouped census and deterministic reproduction, explicit missing loader capability, unchanged original receipts and unresolved status, current-head CI and configured approval. Decoder ownership and portable semantics remain unfinished.
Evidence: 20 authenticated archives reproduce original neutral hashes and complete comparisons in 27.897s; 1,266 unresolved occurrences retained, no native jobs.
[Diagnostic entry](../../Changes/Research/Readers/Holes/SimpleHoleDecoderCensus.md).
Related pending-circle receipt census: one verified case/five archives retains 275 unresolved occurrences, with no inch ambiguity marker and no new SDK replay or native recapture.

## A08c-MoveBodyDecode

Owner: Codex `/root/fix_sqlite_lock`, runner OpenAI, 2026-12-05.
Scope: group the 16 archived move-body decode reports and repair only the evidence-proven rounded metric translation binding.
Dependencies: immutable move-body qualification `00e5c6bb28b1586252e5272580ba0fb146def35e`, existing scalar framing/ownership and original native receipts.
Delivery: separate `codex/catalogue-move-body-decoder` branch; narrow publication base pending parent selection.
Exit: deterministic archived replay preserves exact binary translation and source provenance on the rounded edit, leaves unrelated findings unresolved and rejects ambiguous or mismatched bindings.
Status: bounded archived replay and process controls passed; candidate awaits narrow publication/remote gates. Sixteen archived replays retained unresolved status, with only the exact rounded-coordinate document changing and 15 byte-identical neutral controls. The 13 native-stream positive/refusal scenarios passed in 2.37 seconds. No native recapture, original receipt changes, portable-completeness promotion or product acceptance is authorized.

Delivery integration: `codex/catalogue-move-metric-delivery` applies only this task onto its existing remote dependency. Original measured source and process receipts remain distinct from delivery source. Current delivery checks/publication/review remain pending.

## Reader and writer correction dispatch

Task `A08d-ReaderWriterFailureCorrection` is active, owned by Codex on `codex/reader-writer-correction`.
Scope: dispatch approved reader and writer promotion contracts after failed round trips and preserve diagnostics and candidate patches.
Dependencies: current inference receipts, tracked format rules, independently measured held-out contracts, and the pinned offline qualification image.
Delivery is [PR #532](https://github.com/TryUniCAD/Kit/pull/532). PR #524 retains its separate catalogue reader repair scope.
Exit requires process regression evidence, current-head CI and configured review, followed by separate native acceptance before candidate deployment.
The [change record](../../Changes/Research/Encoder/Correction/ReaderWriterFailureCorrection.md) records the current verification limits.

The same A08d correction owner and PR #532 add the bounded single-format native carrier assessment, reusing PR #534's unchanged retained research files. Dependencies are the two existing traced loader descriptors and the complete native discovery graph. Exit additionally requires a durable assessment receipt, independently measured held-out codec qualification and separate native acceptance. It is not a new layout guess or a cross-format P01 receipt.

A08d saved-carrier correction now has a durable actual-failure assessment and generated patch at base `2a0aff194d1b6332d410282c24038788c91d0244`: baseline 0/7, candidate 7/7 independently measured held-out contracts. The prepared candidate `b3718b7166beae44dce5a1cdd518ce6df2d9e557` additionally passes 184 complete offline native snapshot comparisons. Scope and owner remain PR #532; separate native acceptance, current CI/review and controller handoff qualification remain open. No already repaired live programme base is substituted.

A08d bounded generated candidate native acceptance is established at `b3718b7166beae44dce5a1cdd518ce6df2d9e557`: two trials, eight cases, complete measured semantics, healthy controls, unchanged sources and exact native detail hashes. The separately owned oracle supplied the fresh batch; [retained verifier evidence](../../../re/automation/Acceptance/ReaderWriterCorrection20261207/NativeAccepted/Verification.json) records the outcome. A separate completed correction artifact preserves the original failed and pending records. The repaired live ba58 programme is not switched to this different-base candidate. Current PR CI and configured approval remain blocked by disabled repository Actions; broader format, queue and production completion remain open.

A08d live automatic integration is verified for the known saved-carrier scope: a383's first actual failed batch automatically produced and independently qualified a patch, passed fresh native acceptance, and authenticated handoff to a6ac5b3. The next batch passed on that generated candidate with no manual source repair. [Bounded live proof](../../../re/automation/Acceptance/ReaderWriterLiveCorrection20261207/Proof.json) retains the immutable plan, failed and repaired records, proposal, native detail hashes and subsequent passing receipt. The eight-hour run continues; unsupported future failures, wider coverage, current PR CI/review and queue acceptance remain unfinished.

## A08-ContinuousReaderWriter

Status: active implementation. Owner: Codex troubleshooting agent, branch codex/continuous-reader-writer. Scope: repeated finite source/template reader-writer batches with immutable plans, draining controls and authenticated resume. Dependencies: existing desktop batch and optional separate codec correction delivery PR 532. Delivery PR: [PR 533](https://github.com/TryUniCAD/Kit/pull/533). Exit: complete-suite process evidence, current-head CI and configured review. Native acceptance and broader format coverage remain open. Initial hosted collection collision is repaired with a distinct module name. Reviewer-process compatibility remains blocked by the separately owned PR 516 generated-input budget correction; no policy cap or assertion changes are included here. See [change entry](../../Changes/Research/Encoder/Desktop/ContinuousReaderWriterBatches.md).

### A04-SavedEditTypedIntent: shared carrier dispatch

Owner: Codex on `codex/saved-edit-typed-intent`. Scope: independently edited saved-prism readback through existing traced 133/141 declarations, preserving independently qualified typed intent. Dependencies: saved trim and geometric-owner loader traces, current typed pointer validator, existing native semantic comparator. Delivery PR: [#534](https://github.com/TryUniCAD/Kit/pull/534). Exit: strict public-reader replay of the retained one discovery and seven held-out native saves, followed by repaired-revision fresh native acceptance and current CI/review. Offline prototype passes 184 comparisons; native acceptance remains pending. This is separate from PR #472's primary dimension ownership work and does not close the parent A04 programme. See [change entry](../../Changes/Research/Readers/Saved/SavedEditCarrierReadback.md).

## A08-OwnedNativeHeapRetry

Owner: Codex on `codex/native-crash-retry`. Scope: confirmed unforced owned native heap exit with the witnessed COM Name failure, deferred until cleanup and retried within the existing budget. Dependencies: native attachment identity, observed process exit, existing attempt ledger/backoff and full healthy-control acceptance. Delivery PR: [#535](https://github.com/TryUniCAD/Kit/pull/535). Exit: real process-boundary retry/refusal/exhaustion evidence, fresh native verification, current CI and configured review. The original batch 5 remains failed; no codec rejection or repaired measurement is claimed.

A08-OwnedNativeHeapRetry also prepares explicit per-native-phase disk admission for the blocked restart. The reserve is opt-in and fails before launching on invalid configuration, same-drive temporary storage or insufficient free space. The native smoke proposal remains unexecuted and requires fresh automatic approval; neither the prior rejection nor acceptance gates are bypassed. See [disk reserve](../../Changes/Research/Encoder/Desktop/NativePhaseDiskReserve.md).

## A08-RemainingResearch

Owner Stephen316 / Codex /root, branch codex/remaining-research-consolidation, active. Scope: consolidate the 26 pinned remaining SOLIDWORKS research deliveries, preserving all accepted main behavior, original evidence and existing feature owners. Dependencies: merged lifecycle #529, merged builders #530 and the exact source pins in [the source union](../../../re/automation/Acceptance/RemainingResearch/SourceUnion.md). Exit: verified source inclusion, one published replacement and verified supersession closures; combined current-head CI and configured review remain required. Native, semantic, writer and portable qualification are not completed by supersession. The prior task claims remain historical source/evidence records; this task owns only integration and closure. Live project sync is blocked by missing project scope and automatic rejection of the broader credential request; no remote project update succeeded. [Change entry](../../Changes/Research/Integration/RemainingResearchUnion.md).

A08-RemainingResearch publication: [PR #536](https://github.com/TryUniCAD/Kit/pull/536) (replacement: [PR #600](https://github.com/TryUniCAD/Kit/pull/600)) was the pending delivery for this 26-source stack at publication. Source #536 is now closed unmerged as superseded; its branch remains intact and its native project parent remains unidentified. GitHub readback confirms all 26 originals closed as superseded and all source heads were unchanged before closure; branches remain retained. Source inclusion and closure are complete. Combined acceptance remains checking: the selected suite has 82 successful process cases after the path repair, 12 capability skips and one carrier-inference admission blocked below the unchanged 4 GiB reserve; two additional planning-budget process checks pass. The final SDK/capture selection passes all 10 cases. Pinned Black and Pyright plus scoped steering pass; Pyright reports three existing unrecognized configuration settings. Historical patch context spaces and CRLF bytes remain immutable. Current-head CI, configured review and Windows/native acceptance remain pending. Live project synchronization remains blocked as recorded above.

The follow-up implementation adds progressive sealed-group decoder intake, bounded SDK caught-guard replay and a separately authenticated investigator-only pool/feeder. Original programme repair settings remain unchanged. Revision-pinned process verification and actual live three-stage overlap remain required before claiming that delivery. The recovered native checkpoint later completed all 60 original capture cases and decoder jobs at supervisor revision `c4978ddfe85e8b1dd61dfaa341481dee37b2cf54`, preserving the original native plan and failed attempt. No production decoder repair is inferred from this completion.

## RuntimeMetadataPreflight

Owner: Codex /root, Stephen316. Status: In Progress. Scope: reject missing decoder
fingerprint metadata before programme dispatch and retain it in investigator sparse
worktrees. Dependency: PR #554. Delivery: `fix/runtime-metadata-preflight`, separate
[PR #557](https://github.com/TryUniCAD/Kit/pull/557), with replacement [PR #600](https://github.com/TryUniCAD/Kit/pull/600). Exit: current-head process integration evidence and configured remote
checks/review. See [change](../../Changes/Research/Supervisor/Runtime/RuntimeMetadataPreflight.md)
and [gotcha](../../Gotchas/Research/Supervisor/Investigator/SparseRuntimeFingerprintMetadata.md).

## ResearchStackUnion

Owner: Codex. Status: In Progress. Scope: integrate pinned PRs #536, #538, #539, #540, #541, #543, #545, #548, #554, #557 and #561 without changing their individual feature owners or acceptance exits. Dependencies: source histories and current main. Delivery: [PR #600](https://github.com/TryUniCAD/Kit/pull/600). Exit: verified inclusive replacement, source supersession with traceability, current-head CI and configured review; native qualification remains separate. After source-head and ancestry readback, all eleven source PRs were closed unmerged as superseded by PR #600; their branches and original task evidence remain intact. Seven identified project records retain the replacement and closure readback without changing native status. Project relationships for #536, #543, #554 and #561 remain unverified; their original PR bodies and these owning records retain the exact replacement and unfinished exits. [Integration record](../../Changes/Research/Integration/ResearchStackUnion.md).
## A08b-EvidenceRefill

Status is checking. Stephen316 / Codex owns the bounded SOLIDWORKS refill selector on
`codex/catalogue-evidence-refill`, project item `PVTI_lADOFJcHKs4BtfoKzhSB0zk`
(In Progress). Delivery [PR #616](https://github.com/TryUniCAD/Kit/pull/616). Dependencies are the pinned catalogue,
existing controller, retained case identities and owner-controlled native host.
Exit requires reproducible admission of unseen bounded cases, exclusion of
repeated native rejection without successful counterevidence, and exhaustion
without padding or relaunch. Reader semantics and native qualification remain
separate open requirements.

Use the [bounded selector and offline check](../../Changes/Research/Supervisor/Catalogue/Scheduling/EvidenceRefill.md)
for this guard. Job totals cannot authorize another case after the recipe grid is exhausted.

## A08b-RetainedFirst

Status is active. Stephen316 / Codex owns replay and automatic capture admission
on `codex/retained-first`, project item `PVTI_lADOFJcHKs4BtfoKzhSDbbY`
verified In Progress. Delivery [PR #624](https://github.com/TryUniCAD/Kit/pull/624). Builds on [PR #616](https://github.com/TryUniCAD/Kit/pull/616)
and requires original controller receipts and sealed plans. Exit requires
coverage of all available retained families, changed-input refusal and
a demonstrated stop before the next unstarted repeat cohort. Existing
supervisors keep ownership of launched work. The
[retained replay guide](../../Changes/Research/Supervisor/Catalogue/Scheduling/RetainedFirst.md)
describes the separate investigation and qualification steps.

Stephen316 / Codex owns the [default retained cycle](../../Changes/Research/Supervisor/Catalogue/Scheduling/DefaultRetainedCycle.md)
on `codex/default-retained-cycle` under the same In Progress item. It depends
on #636 and the strict #632 verifier. Exit requires resuming without repeats
and measured readback under the existing capture holds. Qualification remains open.

Stephen316 / Codex owns A08b-OperationFields on `codex/closed-research-cycle`
under this same In Progress item. Depends on #639, the #630 native owner
and the isolated integrated reader. Across 318 retained two-direction revolve
cases only height varied at baseline. The existing edits vary one angle at
a time. Freeze the dimension order before testing a new crossed pair where
the second angle exceeds the first. This distinguishes positional binding
from magnitude order. Admit at most one fresh case, stop after one result
or refusal and keep all other capture holds. Exit requires independent
agreement with the reopened operation on disjoint cases and a refused
swapped mapping. No native conversion qualification is implied.

The square-profile crossed-angle attempt stopped during baseline authoring
because a profile binding was not driving. Its owner exited before any save.
A single revised challenge reuses a retained, independently reopened non-square
profile height and changes both angles. It tests the same positional mapping
with the accidental equal-length constraint removed. Preserve the refusal,
do not repeat either request and stop after this separate comparison.

## A08b-AutonomousResearch

Stephen316 / Codex owns `codex/autonomous-research` on In Progress item
`PVTI_lADOFJcHKs4BtfoKzhSDbbY`. It extends #640 and the #630 native owner.
The 314 midplane revolve cases vary height at a 90 degree baseline. Their
single-angle edits do not distinguish full precision from two-decimal
display recovery on a different starting angle. Test a non-square profile
at 73.1234 degrees. Only after a confirmed gain, test the two-direction
mapping beyond the 318 retained cases and the earlier crossed profile.
Use distinct angles that round to the same display to falsify label-only
binding. Stop each discriminator after one attempt. A refusal cannot fund
another capture. Keep Run37 holds, admission receipts and prior failures.
Exit requires independent comparisons, unseen-case rule validation and an
unchanged-input stop. Research projections alone cannot qualify conversion.

[Supervised research](../../Changes/Research/Supervisor/Catalogue/Scheduling/AutonomousResearch.md)
verified both challenges across 15 saves. Re-entry made zero captures.
Move and scale projections matched 268 independent files. Draft repair
uses the withdrawn case and all retained controls. Production remains open.

## A08b-AdaptiveControls

Stephen316 / Codex owns `codex/adaptive-controls` on In Progress item
`PVTI_lADOFJcHKs4BtfoKzhSDbbY` after #641. Retain all Run37 holds.
Investigate lost offset-start precision and learn the circular sketch
driver from reopened simple holes. The 314 and 318 retained revolve cases,
crossed controls and both fractional challenges leave the major arc
indistinguishable from a folded minor arc. Generate one greater-than-pi
test per untested direction from the verified fractional controls.
Require the reopened angle and its owned read to agree. Stop on refusal
or after all three fields, with no second attempt per control. Exit needs
independent measurements and unchanged-input suppression.

[Adaptive controls](../../Changes/Research/Supervisor/Catalogue/Scheduling/AdaptiveControls.md)
passed 23 new native saves, 80 non-training hole reads and 580 offset-start
file checks. Default startup preserved the capture claims. P01 through P04
remain under measurement. Mirror and up-to target identity remain open.

## A08b-AutoResolve

Stephen316 / Codex owns `codex/auto-resolve` on In Progress item
`PVTI_lADOFJcHKs4BtfoKzhSDbbY` after #642. Resolve withdrawn dimensions,
infer operation switches, and recheck candidates against independent files.
The earlier major-arc and display controls leave both revolve directions
numerically distinct. Inspect retained baselines and edits first. Only if
they lack an exactly equal pair and the previous gain revalidates, admit
one equal pair and edit each direction independently. Require two distinct
owned offsets, native values and rejection of swapped bindings. Stop on
any refusal, prior admission or verified outcome. Retain all other holds.
Exit requires independent holdouts, automatic withdrawal on contradiction,
and an unchanged-input stop. Production qualification stays separate.

### A08b-AutoResolve evidence

[Automatic resolution](../../Changes/Research/Supervisor/Catalogue/Scheduling/AutomaticResolution.md)
ran on `cdbd03e0d`. Both dimension holds cleared. Eight equal-angle
saves and 24 previous controls passed. The second launch kept six claims.
Tangent propagation and offset reversal still require discriminating
evidence. Recipe coverage, native qualification and production deployment
remain open. Delivery branch is `codex/auto-resolve` above #642.

### SW-AUTO-PIPELINE

Codex owns the combined branch `codex/sw-unified-discovery` above #702,
including #693, #743, #661, #660 and #662. [Integration evidence](../../Changes/Research/Workers/SolidWorks/Documents/UnifiedDiscoveryValidation.md)
records the version 2 exposure gate. Twelve rules remain held. Exit requires
independent qualification and complete part and assembly acceptance.

Codex owns unattended recipe selection, capture refill, inference and
independent qualification on top of [#643](https://github.com/TryUniCAD/Kit/pull/643).
[Recipe discovery](https://github.com/TryUniCAD/Kit/pull/644) supplies executable
cases for supported builders. Branch `codex/sw-auto-integration` adds
[challenge readback](../../Changes/Research/Supervisor/Catalogue/Scheduling/ChallengeReadback.md).
Keep this work in progress until fresh independent cases pass the pinned
readers and all remaining unsupported scopes have executable coverage.

[Retained registry reads](../../Changes/Research/Supervisor/Catalogue/Scheduling/RetainedRegistryReads.md)
apply the registered rules across retained saves under SW-AUTO-PIPELINE.
A projection is an individual field comparison. Complete semantic coverage
and independent qualification remain open.

[Retained operation reads](../../Changes/Research/Supervisor/Catalogue/Scheduling/RetainedOperationReads.md)
include active field plans and fillet and draft repairs. Check the unsupported
recipe list alongside the held results before using any count.

### A08b-SwitchChallengeAuthoring

Stephen316 / Codex owns [PR #647](https://github.com/TryUniCAD/Kit/pull/647)
on `codex/sw-auto-refill`, stacked on #643,
under the same In Progress item `PVTI_lADOFJcHKs4BtfoKzhSDbbY`.
Scope: expose the existing typed fillet tangent variant and independent signed
offset/direction controls through ProgressCapture, with offline process planning.
Dependencies: #643, reviewed recipe builders, pinned source and the existing owner guards.
No native resource is claimed. Native calls and supervisor changes are excluded.
Exit: real preparation processes preserve independent controls and reject unsupported
requests; current-head CI and configured review remain delivery gates.
Native switch evidence, decoder promotion and production acceptance remain open.
The [source-bound offline receipt](../../../re/automation/Acceptance/SwitchChallenge/Offline.json)
records 16 passing process checks on Python 3.14.6: six switch cases and ten refusals.
The pre-existing EvidenceRefill.py edit remains outside this delivery.

[SW-AUTO-PIPELINE tangent readback](../../Changes/Research/Supervisor/Catalogue/Scheduling/TangentSwitchReadback.md)
combines #646 and #647 with the retained comparison stack through #649.
Offset reversal remains held by the Run37 scope restriction. Do not treat
that restriction as a successful comparison.

[Registered tangent readback](../../Changes/Research/Supervisor/Catalogue/Scheduling/RegisteredTangentReadback.md)
extends SW-AUTO-PIPELINE after #651. Use the independent native operation
measurement for every saved variation.

## SW-AUTO-PIPELINE-MirrorBody

Owner: Codex mirror worker on `codex/sw-auto-mirror`, above [PR #643](https://github.com/TryUniCAD/Kit/pull/643).
Parent: `SW-AUTO-PIPELINE`, In Progress under the existing owner.
Scope: offline source-only decoding of the 18 retained unmerged mirror-body cases selected by `ReplayRetained.Candidates`.
Dependencies: the pinned FieldCycle SDK, immutable native receipts, prior exact-build mirror loader findings, and the isolated research grammar.
Exit evidence: 72 deterministic archive comparisons, 17 held-out cases, source ownership checks, and altered-source refusal checks.
[Task and delivery record](../../../re/automation/Acceptance/RetainedMirrorBody/Task.json) retains the current PR, evidence hashes, and synchronization limits.
The [change entry](../../Changes/Research/Readers/SolidWorks/Mirror/RetainedMirrorBodyDecoder.md) describes the callable and actual verification.
The broader mirror-family task and native conversion acceptance remain open.

## SW-AUTO-PIPELINE retained comparison recovery

Codex owns `codex/sw-replay-recovery` on top of #653 and #652.
[Supervised registry replay](../../Changes/Research/Supervisor/Catalogue/Scheduling/SupervisedRegistryReplay.md)
uses the pinned SDK and registered readers after capture settles. An isolated
restart preserved the first 32 comparisons, reached 64 and refused altered
evidence. The full retained roster, fresh native qualification and complete
catalogue acceptance remain in progress. Assembly research reads are in
[#654](https://github.com/TryUniCAD/Kit/pull/654).

## SW-AUTO-PIPELINE independent native qualification

In Progress under the pipeline owner on codex/sw-qualified-cohort above
[#655](https://github.com/TryUniCAD/Kit/pull/655). Uses the frozen evidence
gate from #650 and precision-preserving selection from #661. The
[run record](../../Changes/Research/Supervisor/Catalogue/Scheduling/IndependentCohort.md)
records the qualified subset. Exit requires fresh disjoint validation for
every registered rule, automatic publication and complete source coverage.
Held rules and assembly dependencies remain open.

## SW-AUTO-PIPELINE supervised typed replay

In Progress under the pipeline owner on codex/sw-integrated-typed-replay.
Combines #664 and #667 above #666. The [measured replay](../../Changes/Research/Supervisor/Catalogue/Scheduling/SupervisedTypedReplay.md)
reproduced all 2,698 original and typed comparisons. Exit still requires
independent qualification for the eight held rules and full catalogue coverage.

## SW-AUTO-PIPELINE mixed source supervision

In Progress under the pipeline owner on codex/sw-mixed-supervision above
#668 with the isolated #665 CLI reader and #667 part path.
[Measured mixed run](../../Changes/Research/Supervisor/Catalogue/Scheduling/MixedAssemblyReads.md)
covers five assembly documents and four part projections. Exit requires
the missing turbo source, complete semantics, independent evidence and
full catalogue acceptance.

## SW-AUTO-PIPELINE part discovery

In Progress under the pipeline owner on codex/sw-part-discovery above
#669 with the #665 offline reader. The [measured roster](../../Changes/Research/Supervisor/Catalogue/Scheduling/PinnedPartDiscovery.md)
covers all 58 pinned parts and 65 references from five assemblies.
Exit still requires complete feature semantics, independent native
qualification, missing dependencies and whole-document acceptance.
## A08b-DisjointValidation

### A08b-IndependentRefill

Codex owns the offline integration child on `codex/sw-auto-independent-refill`
above PR #650, including PR #644's recipe discovery implementation.
`SW-AUTO-PIPELINE` item `PVTI_lADOFJcHKs4BtfoKzhSOnoE` was verified In Progress.
Scope: select new disjoint executable authoring inputs for frozen learned rules,
preserving exposure, failed validation slots, parked cohorts and existing allowances.
Dependencies: #644, #650, the pinned native owner snapshot and its persistent exposure database.
No vendor session or live guard is owned or changed by this child.
Delivery: [PR #656](https://github.com/TryUniCAD/Kit/pull/656), targeting PR #650.
Exit: replayable case files, repeated process equivalence, finite reservation exhaustion,
failed-slot refusal, unchanged live inputs, current-head CI and actual configured approval.
The [change entry](../../Changes/Research/Recipes/IndependentEvidenceRefill.md)
records eight selected cases for four rules, eight held rules and a zero-case stop after 64 reserved cases.
Fresh native capture, independent rule qualification and production conversion remain open.

### Frozen validation scope

Codex owns `codex/sw-disjoint-validation` above PR #643 for
`SW-AUTO-PIPELINE`, whose native project status remains In Progress.
Scope: freeze registered decoder rules and all prior exposure, then compare
disjoint retained native cases with complete field and edit coverage.
Dependencies: #643's registry, pinned clean worker/reader checkouts and
accepted controller captures with fresh-process native measurements.
No vendor session or live supervisor is owned by this child.
Delivery: [PR #650](https://github.com/TryUniCAD/Kit/pull/650). Exit: revision-bound process verification,
two disjoint native cases per qualified rule, current-head CI and actual
configured approval. Missing independent evidence remains held; broader
native conversion and programme completion remain open.
See [disjoint rule validation](../../Changes/Research/Supervisor/Catalogue/Scheduling/DisjointRuleValidation.md).
The [retained evidence](../../../re/automation/Acceptance/IndependentRules/RetainedEvidence.md)
records 38,811 identities per worker and identical code-3 verifier outcomes.
All 12 registered projections matched exposed native baselines; zero rules
qualified independently. Two disjoint native cases per rule remain required.

SW-AUTO-PIPELINE ? codex/sw-component-parity above #744 ? Assembly readback requires consistent active configurations and translation-only transforms. Native capture and independent qualification remain open.

SW-AUTO-PIPELINE - codex/sw-unattended-fields above #745 - Prioritize one-command
SOLIDWORKS automation first. The pinned corpus launcher and supervised field
expansion keep partial results separate from completion. Eight rules remain held.
## A08c-IndependentReadback

Status is active. Stephen316 / Codex owns the independent native readback
comparison on `codex/catalogue-independent-measurement`. Delivery [PR #620](https://github.com/TryUniCAD/Kit/pull/620).
Project item `PVTI_lADOFJcHKs4BtfoKzhSCffk` was verified In Progress after a rate-limit retry.
The comparison depends on sealed catalogue checkpoints and the original
two-process SOLIDWORKS measurements. Exit requires deterministic comparisons
for every reopened archive in the selected circle and blind boss cases,
including edits and variants, and refusal of changed evidence. The existing
supervisor retains the native host. General semantic acceptance remains open.

## A08c-CircleNativeInventory

Status is active. Stephen316 / Codex owns the P02 feature roster comparison in
`codex/circle-native-inventory`. Project item `PVTI_lADOFJcHKs4BtfoKzhSDcJw`
was verified In Progress. Delivery [PR #622](https://github.com/TryUniCAD/Kit/pull/622). The child depends on [PR #620](https://github.com/TryUniCAD/Kit/pull/620)
and its retained two-process witness checks. Exit requires per-archive independent
roster and order comparisons with source ownership evidence. Feature semantics,
native qualification and unmeasured archive coverage remain open.

## A08c-MeasuredFeatureProgress

Stephen316 / Codex owns this active readback change on
`codex/measured-feature-progress`. Project item `PVTI_lADOFJcHKs4BtfoKzhSElP4`
is In Progress. Delivery [#632](https://github.com/TryUniCAD/Kit/pull/632) depends on [#622](https://github.com/TryUniCAD/Kit/pull/622).
Exit requires independently checking the complete circle and blind boss
timelines and rejecting measured-only matches with extra rows. See
[measured feature progress](../../Changes/Research/Offline/Readback/MeasuredFeatureProgress.md).
## A08c-RectangleReadback

Status is checking. Stephen316 / Codex owns P01 native distance and
region comparison on `codex/rectangle-native-readback`, project item
`PVTI_lADOFJcHKs4BtfoKzhSD3a8` verified In Progress. Delivery [PR #628](https://github.com/TryUniCAD/Kit/pull/628).
Depends on [PR #620](https://github.com/TryUniCAD/Kit/pull/620) and
[PR #618](https://github.com/TryUniCAD/Kit/pull/618). Exit requires
[matching native regions and distance operands](../../Changes/Research/Offline/Readback/RectangleDrivingPairs.md),
a swapped-owner refusal, CI and configured review. Retained partition
semantics and complete native qualification remain open.
## A08c-BossDirectionReadback

Status is active. Stephen316 / Codex owns `codex/boss-direction-readback`.
Project item `PVTI_lADOFJcHKs4BtfoKzhSDa7o` was verified In Progress. Delivery [PR #621](https://github.com/TryUniCAD/Kit/pull/621).
The task depends on [PR #620](https://github.com/TryUniCAD/Kit/pull/620) and sealed Run31 P03 checkpoints.
Exit requires exact archive and decoded output identities with a bound feature,
profile, measured depth, reversal and frame on original, edited and variant
archives. Full operation and document acceptance remain separate obligations.
## Catalogue cut-revolve authoring

Task `family:revolve:cut-revolve` is active, owned by Codex on
`codex/catalogue-dedicated-revolve-cut`. The
[cut capture change](../../Changes/Research/Capture/DedicatedCatalogueRevolveCut.md)
depends on the sealed Run09 failure evidence and the measured selected-stock
cut study. It changes the bounded catalogue capture method. The exit
requires controlled native capture, a driving-angle edit, fresh reopen and
revision-bound measurements. Compile-only checks passed for all four
revolve recipes. The failed cohorts remain sealed and no new capture has run
on this revision.
## A08-CohortSelection

Task `A08-CohortSelection` is In Progress. Owner: Stephen316 / implementation agent on `t3/guard-cohort-selection-fix`.
Project item `PVTI_lADOFJcHKs4BtfoKzhQR9qo` was created and verified In Progress by the coordinating owner.
Scope: source-bound measured-passing successor recipe selection, exact guard candidate staging, and worker-ceiling diagnosis.
Dependencies: PR #573 memory admission, PR #572 cooperative-boundary coordination, completed native reports, and the existing launcher/oracle owner.
Delivery: [PR #576](https://github.com/TryUniCAD/Kit/pull/576); the [change entry](../../Changes/Research/Operations/PassingSuccessorSelection.md) records implementation evidence.
Exit: content-addressed completed-store process checks, unchanged memory/custody gates, current-head CI and actual configured approval, followed by separately measured boundary deployment and native successor acceptance.
Three local shared-suite process cases passed. Live selection across the guard's source-pinned cohorts found P02 45/45 accepted and thin revolve 0/24.
The persisted global Run11 startup-failure ceiling explains Run12's three workers; memory alone admitted five.
No capture, guard, sealed cohort, pinned checkout, ledger or native process was modified. Live deployment, higher-rung recovery, successor acceptance and conversion qualification remain unproven.

### A08-KnownSignatureRecovery

Owner: implementation worker with programme coordination. Project 1 item `PVTI_lADOFJcHKs4BtfoKzhQZjP8` is verified In Progress.
Scope: exact WER-bound startup retries, historical reclassification and memory-gated one-rung recovery through seven.
Dependencies: #573/#577 host ladder, copied incident evidence, reviewed installation boundary and fresh memory admission.
Delivery: separate main-target PR on `codex/known-signature-recovery-20261210`; no live changes.
Exit: process and copied-state evidence, current-head configured review, then separate deployment and native acceptance.
See [the change record](../../Changes/Research/Supervisor/Runtime/KnownStartupRecovery.md).

### A08-KnownRecoveryDefault

The capture operator owns the live boundary. The implementation worker owns the scoped installer on branch codex/known-recovery-default.
The startup recovery and combined candidate project items remain In Progress.
The installer depends on PR #582's recovery policy, PR #586's discovery default, and the reviewed December stage.
The disposable process replay verifies the composition and exact restoration under measured admission.
Independent review and operator activation at the settled boundary remain separate exit conditions.
See the [activation and restore procedure](../../Changes/Research/Operations/KnownRecoveryDefault.md).

### A08-StartupRetryProfile

Owner: verified delivery author `Stephen316` for this bounded implementation only, coordinated with the capture operator.
Agent: T3 Code Codex `/root`, `gpt-6.1-sol` high, worktree `t3-70ed16c8-242cba844b4e567a`. Runner: OpenAI.
Project 1 item `PVTI_lADOFJcHKs4BtfoKzhRW-qc` is In Progress.
Scope: signature-independent single successful future startup retry, a 600-second repeat window, and reversible Marketplace startup configuration.
Dependencies: PR #582 policy, PR #588 installer, PR #597 fault matching, dedicated capture account, and a reviewed drained deployment boundary.
Historical delivery: [PR #598](https://github.com/TryUniCAD/Kit/pull/598), stacked on #597 and closed unmerged as superseded; its source branch remains. The later published [#604](https://github.com/TryUniCAD/Kit/pull/604) and [#606](https://github.com/TryUniCAD/Kit/pull/606) policies are integrated with [replacement #603](https://github.com/TryUniCAD/Kit/pull/603); their source PRs are closed unmerged as superseded with branches and unfinished acceptance preserved. The later confirmed-startup-exit policy supersedes the earlier single-retry ceiling, while unconfirmed and interrupted failures do not count as clean.
Exit: shared-suite process evidence, source-bound private upgrade replay, independent bundle review, then separately scheduled profile migration and native acceptance.
Two shared-suite wrappers passed, covering 47 filesystem scenarios and three profile command refusals without registry mutation.
The private upgrade replay passed for all three recorded predecessor installs and restoration.
The tested implementation revision is `274b73ed27f94428e0dbd030f529f6a9e731c136`; its pinned module hashes are retained in the private upgrade receipt.
Native project readback confirms In Progress, assignee `Stephen316`, the exact Agent session, Runner OpenAI, delivery link, and bounded evidence.
The initial GraphQL metadata rate limit was recovered through direct API updates; no credential was requested or stored.
PR CI currently fails reviewer process compatibility at `CheckPlanBudget` with `input_complete=false`; configured code approval remains separate and pending.
Planning links and forge snapshot are refreshed, with no deployment date assigned.
The current capture hosts share the interactive account, so application to that profile is blocked pending dedicated account preparation.
No live installation, canary, merge, or crash-prevention claim is made.
See the [change entry](../../Changes/Research/Supervisor/Runtime/SuccessfulStartupRetryProfile.md) and [profile procedure](../../../re/automation/Operations/CaptureGuard/Profiles/StartupProfile.md).

### A08-CombinedCandidate

Owner: implementation worker with programme coordination. Project 1 item `PVTI_lADOFJcHKs4BtfoKzhQZjRo` is verified In Progress.
Scope: local integration of main, #575 through #581 and the startup recovery delivery, with an unarmed deployment bundle.
Dependencies: exact dependency heads, local full relevant suites, reviewed custody boundary and retained rollback bytes.
Delivery: local integration branch only; no GitHub merge or main push.
Exit: exact candidate pin, pass and fail counts, conflict dispositions and private bundle manifest.
Native thin-revolve and written-edit recapture remain unproven until an authorized canary runs.

### B13-MixedVariantAdmission

Owner: implementation worker with programme coordination; source task B13-CAPTURE-AUTOGATE-20261210 remains In Progress under PR #572.
Scope: local core-plus-572 integration, immutable per-batch variant holds, exact-source passing evidence, visible held variants and serial-probation-safe repair canaries.
Dependencies: core candidate 89b9313db, PR #572 head c313e03561abf739243c9af50a446c69d8df1bdc, source-bound native repair evidence and reviewed boundary installation.
Delivery: local branch codex/combined-variant-gate-followup-20261211 and a separate unarmed bundle; the ready core remains unchanged.
Exit: full relevant local suite, native regression controls and independently measured deployment; no native success is claimed from process fixtures.
See [mixed admission](../../Changes/Research/Operations/MixedVariantAdmission.md).

See [discovery research default](../../Changes/Research/Operations/DiscoveryResearchDefault.md) for the scoped offline-verified installer and its owner handoff.

### A08-CATALOGUE-DESKTOP-STANDBY

Owner: delegated T3 Code implementation session on `codex/solidworks-standby-pool`. The [project item](https://github.com/orgs/TryUniCAD/projects/1?pane=issue&itemId=PVTI_lADOFJcHKs4BtfoKzhQuu6o) is In Progress.
Scope: opt-in standby processes and hash-bound verifier copies for desktop `fresh_process` capture.
Dependencies: [PR #586](https://github.com/TryUniCAD/Kit/pull/586) at `de1c8ea4fe13e896ba8ae2a9b7a428001fae8a0a` and the licensed SOLIDWORKS oracle.
Delivery: [draft PR #587](https://github.com/TryUniCAD/Kit/pull/587) and its [verification record](../../Changes/Research/Supervisor/Catalogue/Scheduling/SolidWorksDesktopStandby.md).
Exit: a matched one-worker native smoke, verified receipts and idle-exit replacement, current-head CI and configured review. The live SOLIDWORKS owner blocked native admission.

## A08-OwnedAttachRecovery

Owner: Codex implementation worker, branch `codex/catalogue-owned-attach-recovery`, runner OpenAI, 2026-12-14.
Status: checking in [PR #596](https://github.com/TryUniCAD/Kit/pull/596). Current-head CI, configured approval, and process-suite execution remain pending.
Scope: restore per-group recovery for current attachment timeout diagnostics and native exits observed during owned cleanup.
Dependencies: main `218701b09e38ac8832d59273a0183dc17b3a5c55`, existing desktop group recovery, and read-only Run20 incident evidence.
Project item `PVTI_lADOFJcHKs4BtfoKzhRUfEc` was set to In Progress and read back with its owner and runner.
Exit: controlled process recovery and refusal scenarios, current-head CI and actual configured approval.
Merge-queue acceptance, native startup root-cause analysis, and later-cohort deployment remain separate.
The operator retains the native oracle and prohibits a canary.
No live process or file under the capture and runner roots is changed.
See the [change and evidence record](../../Changes/Research/Workers/SolidWorks/Attachment/OwnedAttachmentRecovery.md).
### A08-CatalogueDecodeFindings

Status: active. Owner: Codex. Project item: `PVTI_lADOFJcHKs4BtfoKzhSB1dE`, In Progress. Scope: deterministic grouping of unresolved reader findings from retained catalogue attempts, with one traced exemplar per finding and decoder revision. Dependencies: a retained authoring plan, submission roster, SQLite ledger and content-addressed receipt and result objects. Delivery: [PR #614](https://github.com/TryUniCAD/Kit/pull/614).
Exit: show exact-path groups and qualification blockers on retained runs, verify content mismatches fail at the command boundary, and pass the normal PR and queue gates. Follow the [command and verification record](../../Changes/Research/Automation/CatalogueDecodeFindings.md). Decoder-rule repair, independent native acceptance and portable qualification remain separate open work.
## A08-LocalLoaderEvidence

Owner: Codex implementation child on `codex/local-loader-evidence`.
Status: checking. Scope: a local, pinned REA 6.7.0/Ghidra loader-query capability and sanitized evidence contract.
Base: main `218701b09`. Original delivery: [PR #542](https://github.com/TryUniCAD/Kit/pull/542). Consolidated delivery: [PR #608](https://github.com/TryUniCAD/Kit/pull/608) on `codex/loader-serializer-consolidated`; the original source tip remains an ancestor.
Dependencies: licensed external SOLIDWORKS modules, verified local Ghidra 12.1.2 and Java 21, existing research evidence machinery.
PR #541 remains open at `f8501360633bddacdc78becd75e7ef5b77941d0a`, targeting its own parent branch.
This task does not inherit that branch or edit its investigator checkout.
The parent owns native application capture. This child owns static analysis only.
Exit: real target-bound REA query, retained local snapshot and project, guarded adapter process checks, independent P1/P2 source review and scoped publication.
Remote CI, configured approval and native project synchronization remain unavailable as recorded by the parent.
Decoder field rules, dynamic traces, model spending, new capture and CAD acceptance are outside this exit.
The [source-bound proof](../../../re/automation/Acceptance/LocalLoaderEvidence/CapabilityProof.json) records ten real process scenarios and two target-bound loader queries.
The persistent project was saved separately because REA's Windows analysis database is ephemeral.
The parent independently checked implementation head `d93a9cac1aea9bae3049fce33275473b60334792` and reported no P1/P2 issue within the bounded static-query contract.
The subsequent per-query snapshot-retention repair has refreshed source-bound process evidence.
The capability proof records exact source hashes. Formal configured approval and remote acceptance remain pending.

## A08c-OwnerTrace

Current PR 608 repair: two Java CodeQL findings prompted explicit row-arity and function-null guards. Existing source-bound configurations must be re-prepared. Earlier analyzer and process evidence retains its original source hashes; fresh Ghidra execution and current-head CI remain pending. See the [repair entry](../../Changes/Research/Loader/OwnerTraceCodeqlGuards.md).

Status: checking. Owner: Codex serializer owner-chain implementation session, originally on `codex/serializer-owner-chain`. Consolidated delivery: [PR #608](https://github.com/TryUniCAD/Kit/pull/608) on `codex/loader-serializer-consolidated`; original [PR #544](https://github.com/TryUniCAD/Kit/pull/544) and its source tip remain recorded.
Scope: authenticate five current model RTTI roots and expose fixed, budgeted local graph and field queries.
Dependencies: PR 542 exact source `445c6db570163d7211cd3ececd5dbc35f7c5063c`, verified current model binding and a private exact-target project copy.
PR 542 and PR 543 were refreshed on 2026-12-09; the original observation is retained. PR 542 and PR 544 remain open while consolidated delivery transfers; PR 543 remains separate and retains its exact source pin.
This child does not change those checkouts or the parent journal of 131 model charges.
Resource: static model analysis only; the parent owns native CAD and the separate archive-module analysis.
Original delivery: [PR 544](https://github.com/TryUniCAD/Kit/pull/544); consolidated delivery: [PR 608](https://github.com/TryUniCAD/Kit/pull/608); [change entry](../../Changes/Research/Loader/SerializerOwnerTracing.md).
Exit: source-bound real-process scope, tamper, stale-handle and budget refusals, plus current-target field evidence and the exact unresolved owner edge.
The [local acceptance record](../../../re/automation/OwnerTrace/Acceptance.json) retains source hashes and sanitized provenance.
The 17-scenario baseline process proof passed at its recorded source hashes.
The final five-action source delta passed for the current end specification, typed data references and unqualified predicates.
The conservative complete attempt stopped at 24 actions; the registered process test and UTF-8 planning check also passed.
The [findings](../../../re/automation/OwnerTrace/Findings.md) retain the exact unresolved active-display-to-driving-parameter join.
Retained-control replay, runtime owner/cursor confirmation, decoder qualification and every CAD acceptance condition remain open.
Native project synchronization and formal remote review/Actions are unavailable under the supplied operator constraints.
Pending project updates are the child claim, native In Progress status, agent/runner, delivery link and evidence readback.
Remote readback at source commit `ec5a33bcbae015770f3434f0bf08c3cb705567cc` found a mergeable PR but no qualifying CI or configured approval.
The external code-owner report failed; its accompanying review was skipped because the integration had no remaining credits.
This child is not formally merge-ready, and no merge, queue enrollment or watch was requested.
## B13-SW-GuardRecoveryParallel

Task `B13-SW-GUARD-RECOVERY-PARALLEL-20261210` is owned by the guard recovery implementation agent. It depends on PR #568 and the pinned capture deployment. The active scope fixes counts initialization before generated entries reach the same-loop status summary and retains stopped-guard custody evidence. The [change entry](../../Changes/Research/Operations/GuardGeneratedCountsRecovery.md) records local regression and resumed capture evidence. Original progress baselines, sealed Run09 and source/configuration pins are preserved. Run08 drained before sealing, so no surviving owner required adoption. Exit still requires current delivery review and five-process native concurrency/memory evidence; conversion qualification remains separate.

Project synchronization was attempted after the recovery. PR #568 has no directly linked project item; the broader native project inventory request failed with an API rate-limit error. Updating and reading back the existing capture task card remains pending; no remote status change is claimed.

Original delivery [PR #569](https://github.com/TryUniCAD/Kit/pull/569), stacked on #568, closed unmerged as superseded by [PR #601](https://github.com/TryUniCAD/Kit/pull/601); the local focused gate passed and live capture resumed. Configured review was requested, remote checks are not yet reported, and no merge or five-process acceptance is claimed.


### Research delivery consolidation follow-up

Owner: Codex research integration worker. Scope: retain the source heads listed in the [research delivery consolidation](../../Changes/Research/Integration/ResearchDeliveryConsolidation.md) in [PR #600](https://github.com/TryUniCAD/Kit/pull/600), including capture, readback, recipe, loader and sketch research. Dependencies: the original source histories and separately owned reader and operations deliveries. Exit: verified current source-head ancestry and traceable supersession, followed by current-revision CI, configured review, and each original task's independent evidence. The research union does not complete native or production acceptance. Project GraphQL synchronization was rate limited; updating and reading back affected cards and delivery links remains pending.

Working-file research can retain [held case bindings](../../Changes/Research/Inference/Capture/WorkingHeldCaseBindings.md) in run-local receipts after its challenge is saved. These predictions do not release supervisor holds or authorize capture.

For working mirror-body sources, the [source-specific mirror comparison](../../Changes/Research/Inference/Working/WorkingMirrorNativeComparison.md) can distinguish a raw decode from a match to that exact archive's retained training receipt. Neither result establishes independent qualification or native conversion acceptance.

The offline [missing-component challenge](../../Changes/Research/Inference/Assemblies/MissingAssemblyComponentChallenge.md) compares working assembly reads with and without explicitly pinned candidate files. A linked candidate remains unqualified until its native component identity is independently established.

Working assembly research can use [explicit library discovery](../../Changes/Research/Inference/Assemblies/ExplicitAssemblyLibraryDiscovery.md) to identify pinned candidates outside its original search root. Native component identity remains unverified until separately established.

The [assembly dependency metadata cross-check](../../Changes/Research/Inference/Assemblies/AssemblyDependencyMetadataCrossCheck.md) can reject candidates whose saved creation or configuration fields conflict. Matching fields do not prove native component revision identity.

The [assembly source placement and mate audit](../../Changes/Research/Inference/Assemblies/AssemblySourcePlacementAudit.md) reports saved transform and selector coverage, with an optional comparison against a pinned serialized document. It does not qualify binary placement or mate topology.

The opt-in [working assembly placement receipt](../../Changes/Research/Inference/Assemblies/WorkingAssemblyPlacementReceipt.md) binds that audit to a strict working read without changing holds or acceptance.

The [centre rectangle and hexagon catalogue builders](../../Changes/Research/Inference/Bosses/CenterRectanglePolygonCatalogue.md) compile standalone sketch controls with independent edit and reopen checks; their native behavior remains unverified until captured.

The four [standalone sketch slot catalogue builders](../../Changes/Research/Inference/Sketches/StandaloneSketchSlotCatalogue.md) include source-pinned recipes and independent arc-midpoint checks; native slot behavior still needs capture.

The [SOLIDWORKS sketch finalizer](../../Changes/Research/Inference/Sketches/SolidWorksSketchFinalization.md) uses solver-reported point and segment status to dimension the remaining freedom. Measurements retain finalizer dimensions under the `KitFinalize_` prefix for inspection during capture and reopen.

The [ellipse and parabola sketch builders](../../Changes/Research/Inference/Sketches/EllipseParabolaSketchCatalogue.md) include source-pinned conic geometry and edit checks; the rho-based conic remains held.

The [angular and radial sketch dimension catalogue](../../Changes/Research/Inference/Sketches/AngularRadialSketchDimensions.md) binds native dimension type and attachment checks; other dimension recipes retain their existing holds.

The [driven, linked and tolerance dimension builders](../../Changes/Research/Inference/Sketches/DrivenLinkedToleranceSketchDimensions.md) verify their native controls and attachments on reopen; capture remains required.

The [arc-length and ordinate sketch dimension builders](../../Changes/Research/Inference/Sketches/ArcLengthOrdinateSketchDimensions.md) include native dimension and attachment checks; their native capture is still pending.

The [seedless sketch edit catalogue](../../Changes/Research/Inference/Sketches/SeedlessSketchEditCatalogue.md) covers seven written operations with reopened geometry checks; native capture remains pending.

The [two-block combine catalogue](../../Changes/Research/Inference/Authoring/TwoBlockCombineCatalogue.md) binds add, subtract and common to separately pinned seed and recipe rows with native source and result checks; native capture remains pending.

The [delete and copy body catalogue](../../Changes/Research/Inference/Authoring/DeleteCopyBodyCatalogue.md) binds native feature, source and individual result checks; the cut-dialog keep-body recipe remains held.

The [fixed solid chamfer catalogue](../../Changes/Research/Inference/Authoring/FixedSolidChamferCatalogue.md) covers four written chamfer definitions with source topology and result checks; native capture remains pending.

The [fixed solid fillet catalogue](../../Changes/Research/Inference/Offsets/FixedSolidFilletCatalogue.md) binds three written fillets to source topology and analytic result checks; native capture remains pending.

The [linear and circular feature pattern catalogue](../../Changes/Research/Inference/Authoring/LinearCircularFeaturePatterns.md) binds discrete count edits, source axes and independently measured instances; native capture remains pending.

Qualification-only sketch corner and path builders and their current evidence are described in [Sketch corner and path catalogue](../../Changes/Research/Inference/Sketches/SketchCornerAndPathCatalogue.md).

Qualification-only sketch mirror builders and their current evidence are described in [Sketch mirror catalogue](../../Changes/Research/Inference/Sketches/SketchMirrorCatalogue.md).

Qualification-only triangle, segmentation and circular sketch pattern builders are described in [Planar sketch and pattern qualification](../../Changes/Research/Inference/Sketches/PlanarSegmentCircularSketchCatalogue.md).

The editable qualification-only linear sketch pattern is described in [Editable linear sketch pattern qualification](../../Changes/Research/Inference/Sketches/EditableLinearSketchPatternCatalogue.md).

Qualification-only 3d polyline and spline builders are described in [3d polyline and spline qualification](../../Changes/Research/Inference/Sketches/ThreeDimensionalAndSplineSketchCatalogue.md).

The qualification-only editable split-body builder is described in [Editable split-body qualification](../../Changes/Research/Inference/Authoring/EditableSplitBodyCatalogue.md).

The qualification-only feature-mirror builder is described in [Feature mirror pattern qualification](../../Changes/Research/Inference/Authoring/FeatureMirrorPatternCatalogue.md).

Qualification-only move and offset face builders are described in [Move and offset face qualification](../../Changes/Research/Inference/Offsets/MoveAndOffsetFaceCatalogue.md).

Qualification-only delete and fill face builders are described in [Delete and fill face qualification](../../Changes/Research/Inference/Authoring/DeleteAndFillFaceCatalogue.md).

The qualification-only delete and patch face builder is described in [Delete and patch face qualification](../../Changes/Research/Inference/Authoring/DeletePatchFaceCatalogue.md).

The qualification-only rotate-face builder is described in [Rotate face qualification](../../Changes/Research/Inference/Authoring/RotateFaceCatalogue.md).

The qualification-only sheet base flange builder is described in [Sheet metal base flange qualification](../../Changes/Research/Inference/SheetMetal/SheetMetalBaseFlangeCatalogue.md).

The qualification-only sheet parameter builder is described in [Sheet metal parameter qualification](../../Changes/Research/Inference/SheetMetal/SheetMetalParametersCatalogue.md).

The qualification-only sheet tab builder is described in [Sheet metal tab qualification](../../Changes/Research/Inference/SheetMetal/SheetMetalTabCatalogue.md).

The qualification-only solid-to-sheet builder is described in [Solid-to-sheet qualification](../../Changes/Research/Inference/SheetMetal/SolidToSheetCatalogue.md).

The qualification-only sheet cross-break builder is described in [Sheet metal cross-break qualification](../../Changes/Research/Inference/SheetMetal/SheetMetalCrossBreakCatalogue.md).

The qualification-only sheet edge-flange builder is described in [Sheet metal edge flange qualification](../../Changes/Research/Inference/SheetMetal/SheetMetalEdgeFlangeCatalogue.md).

The qualification-only sheet flat-pattern builder is described in [Sheet metal flat pattern qualification](../../Changes/Research/Inference/SheetMetal/SheetMetalFlatPatternCatalogue.md).

Qualification-only flattened state and visible bend-line cases are described in [Flattened state and bend-line qualification](../../Changes/Research/Inference/SheetMetal/SheetMetalFlattenAndBendLinesCatalogue.md).

The qualification-only sheet flat-configuration builder is described in [Sheet metal flat configuration qualification](../../Changes/Research/Inference/SheetMetal/SheetMetalFlatConfigurationCatalogue.md).

Qualification-only sheet unfold and fold builders are described in [Sheet metal unfold and fold qualification](../../Changes/Research/Inference/SheetMetal/SheetMetalUnfoldFoldCatalogue.md).

The `sm-break-corner` qualification route records the pinned sheet seed, typed source face, chamfer distance and independently checked corner planes and mass after reopening. Its written 5 mm baseline and 4 mm edit have offline compiler and synthetic-receipt checks only; native execution remains unverified. See [the change entry](../../Changes/Research/Inference/SheetMetal/SheetBreakCornerQualification.md).

The `sm-sketched-bend` qualification route records the pinned sheet, its bend line and fixed-side reference, the typed bend settings, and formed geometry. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Sketches/SheetSketchedBendQualification.md).

The `sm-jog` qualification route records its pinned sheet, bend line, fixed-side reference, typed jog settings and predicted two-bend geometry. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/SheetMetal/SheetJogQualification.md).

The `sketch-on-face` qualification route records a pinned block, the circle and its typed top-face support and transform. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Sketches/FaceSupportedSketchQualification.md).

The `ref-com` qualification route records a center-of-mass reference and its updated point after a driving block-width edit. Only interop compilation and synthetic receipt checks have run; native creation, point access and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Authoring/CenterOfMassReferenceQualification.md).

The `sk-convert` qualification route records converted top-face lines and their defining source-edge relations on a pinned block. Only interop compilation and synthetic receipt checks have run; native relation resolution and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Authoring/ConvertFaceEdgesQualification.md).

The `surface-planar` qualification route records a sketch-bounded planar sheet and its updated boundary and area after a driving width edit. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/PlanarSurfaceQualification.md).

The `surface-offset` qualification route records a pinned seed sheet, its typed offset source, and both sheet boundaries after a driving distance edit. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/OffsetSurfaceQualification.md).

The `surface-extend` qualification route records a pinned seed sheet, the selected edge and typed extension, and the resulting sheet after a driving distance edit. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/ExtendSurfaceQualification.md).

The `thicken` qualification route records a pinned seed sheet, typed source and one-sided solid after a driving thickness edit. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/ThickenSurfaceQualification.md).

The `extrude-surface` qualification route records a single-ended open-line surface extrusion and its typed settings and boundaries. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/ExtrudedSurfaceQualification.md).

The `revolve-surface` qualification route records a full cylindrical surface revolution, its source axis and circular boundaries. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Sketches/RevolvedSurfaceQualification.md).

The `sweep-boss` qualification route records its native profile and path, resulting cylinder and diameter edit. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Bosses/BossSweepQualification.md).

The `sweep-surface` qualification route records its native profile and path and the resulting sheet boundaries. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/SurfaceSweepQualification.md).

The `sweep-thin` qualification route records its native profile and path, thin-wall settings and resulting one-sided solid. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/ThinSweepQualification.md).

The `sweep-cut` qualification route records its pinned block, face-supported path, native profile and semicylindrical cut. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/CutSweepQualification.md).

The `sk-block-definition` and `sk-block-instance` qualification routes record a shared native block definition and, where requested, instance transforms and ownership. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Sketches/SketchBlockQualification.md).

The `pattern-curve`, `pattern-sketch` and `pattern-table` qualification routes record their native seed and direction or placement controls alongside independently checked instance geometry. Only interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Authoring/GuidedFeaturePatternQualification.md).

The `curve-helix`, `curve-spiral` and `curve-xyz` qualification routes compare reopened native controls and trimmed curve geometry against their written cases. Interop compilation and synthetic receipt checks have run; native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/ReferenceCurveQualification.md).

The `curve-composite` and `curve-ref-points` qualification routes also bind their reopened source entities and analytic path geometry. Their native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/ReferencedCurveQualification.md).

Sheet conversion requires its native definition interface in the selected interop; older assemblies hold that case while allowing the rest of the capture source to compile. See [the capability note](../../Changes/Research/Inference/SheetMetal/SheetConversionInteropCapability.md).

The `loft-boss`, `loft-cut` and `loft-surface` qualification routes compare their source profiles and resulting geometry with independent predictions. The surface loft uses parent sketches because no feature data interface is documented for that type. Native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/LoftPairQualification.md).

The `surface-filled` and `boundary-surface` qualification routes bind their square source sketches and contact or direction controls, then independently check the reopened planar patch. Native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/SquarePatchQualification.md).

The `boundary-boss` and `boundary-cut` qualification routes bind direction one to the reviewed paired profiles and check the resulting solid against independent mass and vertex predictions. Native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/BoundarySolidQualification.md).

The `loft-thin` and `loft-centerline` qualification routes bind circular source profiles and native wall or centerline controls to independent solid geometry checks. Native creation and reopening remain unverified. See [the change entry](../../Changes/Research/Inference/Surfaces/CircularLoftQualification.md).

## SOLIDWORKS registry repair dispatch

The registry repair handoff belongs to the SOLIDWORKS qualification owner.
Task `SW-RegistryRepairDispatch` delivers on `fix/repair-dispatch` above owner
revision `bcbea16ac40c7b398786ba14d45a70d0976a7365`.
It uses the retained registry measurements, Windows capture compilation and
a writable owner remote. Its exit condition is a failing recipe ticket that
passes isolated agent dispatch, compilation, checker replay, integration and
one-time retry selection. Native feature acceptance remains in the owner loop.

See [Registry repair dispatch](../../Changes/Research/Supervisor/Catalogue/Scheduling/RegistryRepairDispatch.md)
for operation and the verification boundary.
If the dispatcher waits during shutdown, check the
[early failure record](../../Changes/Research/Supervisor/Runtime/DispatchFailureEvidence.md)
and [lock behavior](../../Gotchas/Research/Supervisor/Runtime/DispatcherShutdownWait.md).

The follow-up `SW-RegistryReaderRepairRoute` delivers on
`fix/repair-reader-route` above `codex/sw-owner-evidence`. The registry
qualification owner retains native capture custody. The route depends on the
configured reader pin, the owner's retained captures and an authorized
fast-forward reader remote. Its exit condition is a scoped reader repair
that passes offline replay and parameter comparison, produces a fresh pin,
and selects its covered recipes for one retry after handoff.
GitHub Projects synchronization was attempted through the CLI and GraphQL.
The CLI returned an unknown owner type and GraphQL was rate-limited.

See [Registry reader repair route](../../Changes/Research/Supervisor/Catalogue/Scheduling/RegistryReaderRepairRoute.md)
for operation, limitations and verification.

Guided-pattern owner selection reports same-name typed candidates on ambiguity; see [the change entry](../../Changes/Research/Capture/GuidedPatternOwnerDiagnostics.md). Live capture remains necessary to identify and resolve historical anonymous lookup failures.

## SW-AUTO-PIPELINE capture readback

The pipeline owner continues [PR #749](https://github.com/TryUniCAD/Kit/pull/749) under the existing registry guard and pinned reader. [Capture readback](../../Changes/Research/Capture/SolidWorks/NativeCaptureReadback.md) covers boundary cuts, sweep cuts, reference curves and partial ellipses. Exit requires fresh controlled captures and independent verification on unseen inputs. The project remains In Progress.
