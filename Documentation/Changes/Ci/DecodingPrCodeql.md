# Conditional pull request CodeQL

GitHub-managed Code Quality does not expose a per-pull-request decoding filter.
The repository workflow `CodeqlPullRequest.yml` replaces that service after rollout.
It retains Actions, C#, Java/Kotlin, JavaScript/TypeScript and Python analysis on other pull requests.

The scope job checks out an immutable accepted default-branch revision. Its selector reads
`CodeqlDecoding.json` from that same revision and compares exact base and head
commits. Only the complete eligible decoding path set can skip PR analysis.
Writer, mixed, renamed-from-writer, planning-only, empty, divergent

The scope job checks out the immutable target-base revision. Its selector reads
`DecodingResearch.json` from that same revision and compares exact base and head
commits. Only the complete eligible decoding path set can skip PR analysis.
Production, writer, mixed, renamed-from-production, planning-only, empty, divergent
and comparisons of 300 files or more retain analysis. Missing trusted selector
or policy retains full PR analysis; API errors and invalid policy fail the gate.
Binary decoding assets can skip PR CodeQL, but still require full queue acceptance.
The queue selector retains its separate textual-patch requirement.

`PR CodeQL result` fails unless selection succeeds and the selected analysis either
succeeds or is explicitly skipped for decoding scope. CI aggregation requires it.
CodeQL runs once on non-decoding PRs before queue enrollment. Merge-group and
post-merge push jobs skip duplicate CodeQL analysis, including for decoding PRs.
Explicit manual full audits retain CodeQL. The existing maximal Python suite,
Java research configuration, model extensions, trusted-base findings enforcement, native GitHub alerts, dependency ownership verification
and findings classification move with the PR analysis. Other queue security
workflows retain their independent policy. Decoding execution and tests are
separate from this CodeQL workflow.

## Activation

Keep managed Code Quality enabled until this workflow and trusted selector have
merged, their checks have passed, and the trusted default-branch CI allowlist
recognizes the result. Then an administrator can set Code Quality setup state to
`not-configured` through the supported repository API. Do not disable the Actions analysis language, other queue security scans, or
protection requirements. Historical managed
findings remain available. Native project synchronization is pending project access.

## Verification

Process coverage exercises the real selector and CI aggregate commands. Existing
queue binary refusal coverage remains in place. PR selection cases cover eligible
text and binary research, companions, mixed code, renames, writers, invalid or
missing policy, API refusal, oversized and divergent comparisons. Remote CI and
configured review were required before the activation recorded below.

configured review are required before activation; no activation is claimed here.

The findings gate runs with isolated Python imports from a sparse checkout of
the immutable PR base. Rules, query suites and model extensions use that same
trusted checkout. C# and Java include research sources to avoid an empty database.
The proposed source remains the analysis target. Native SARIF upload is enabled.

## Trusted enforcement

The existing trusted CI aggregator independently classifies the PR comparison
with accepted default-branch policy. It compares the actual verified merge
revision's workflow blob with the accepted workflow, then requires all five
analysis and native-publishing jobs for non-decoding scope. Modified enforcement
graphs fail closed and need a separate trusted rollout; check names alone do not
authorize success. Existing run, check-suite, app and revision checks remain.

Analysis uses a read-only token. Native alert publication runs in fresh jobs
with pinned official artifact and SARIF actions, exact analyzed ref/SHA and no
candidate checkout or candidate command. Findings still block readiness, and
alerts are published even when findings fail analysis. No new privileged trigger
or security suppression is introduced. The accepted default-branch rollout and current-head replacement checks passed before activation.

or security suppression is introduced. Initial activation remains pending the
trusted default-branch rollout and all current-head gates.

The dependency-ownership rebuild also uses the accepted builder and its locked
compiler, while reading the proposed board sources as data. Package lifecycle
scripts are disabled. Proposed build scripts never execute in the analysis job.

Accepted-policy checkout outputs use a descriptive `accepted_policy` name and
validate the exact commit digest. This distinguishes their default-branch
provenance from CodeQL's heuristic PR-head output names without changing any
query, suppression, permission or analyzed source.

## Production decoding

The administrator confirmed that the exemption includes production decoding,
not only research/evidence. CodeQL scope uses its own `CodeqlDecoding.json` policy,
separate from lightweight queue acceptance in `DecodingResearch.json`. Production
readers/codecs and decoding commands can qualify, with test and documentation
companions. Shared interchange model, enum and validation runtime changes retain
CodeQL even when they accompany decoder changes. Every changed and renamed path must qualify;
writer, encoder, emission, packing, authoring and unrelated runtime paths retain
CodeQL. Companion-only PRs do not qualify. Production decoding keeps full queue
acceptance and all other applicable checks.

Process coverage checks production decoders alone, related tests, shared model changes, mixed
writer changes, renames from writers, emit/pack/author code and ordinary runtime
changes. The accepted default-branch policy controls these exemptions.

Primary research paths are limited to listed decoding studies and evidence;
there is no blanket `re/` exemption. Planning/bundle builders and unrelated
inference runtime changes retain CodeQL, including when mixed with decoding
changes. The real selector process covers these infrastructure counterexamples.

Executable companions under `src/` are not permitted. A decoder change cannot
waive analysis of shared interchange runtime by accompanying it. The mixed-model
process counterexample retains CodeQL; pure production decoder changes remain
exempt. Dedicated serialization decoder entry points are primary paths rather
than a general shared-runtime companion exception.

## Activation evidence

On 2026-12-05, the administrator-authorized replacement was activated after main `32d8c3821b75b0e9fafede72fca0f4ab6b4b735e` contained the workflow and trusted aggregate enforcement. All five language analyses, all five native SARIF publication jobs and the final result passed on PR466 head `0f3038749f914fb4d9d446c1e364abf505513b73` in [workflow run 47537550498](https://github.com/TryUniCAD/Kit/actions/runs/47537550498); CI Agg also passed. The supported setup API returned `state: not-configured` after the update. Other security scans and queue acceptance remain enabled.

An already-running managed Python scan subsequently failed while uploading to the disabled service, with a configuration error rather than a reported source defect. Preserve that historical result and refresh current-head CI under the accepted replacement; do not overwrite its check or bypass queue acceptance. See [the in-flight upload gotcha](../../Gotchas/Ci/Queue/ManagedScanUploadAfterDisable.md).

## Repository identity during aggregation

The aggregate adapter explicitly copies the Actions context repository getter when adapting the event name. A spread-only copy lost owner/repository identity and issued a malformed policy request, conservatively retaining full analysis. The repair preserves complete accepted-policy classification and every workflow-integrity and findings gate. See [the context getter gotcha](../../Gotchas/Ci/Queue/ActionsContextRepositoryGetter.md).

The trusted C#/Java configuration retains both full suites through exact query-pack versions. [The C# unknown-type query repair](CsharpUnknownTypeQueries.md) records the seven scanner false positives found in PR499, required COM casts, immutable trusted rollout and pending revised scan evidence.

After an accepted policy or query-pack repair lands, rerun the complete PR CodeQL workflow. A failed-job retry retains the successful selector’s previous immutable policy digest. [The cached-policy retry gotcha](../../Gotchas/Ci/Queue/CachedCodeqlPolicyOnRetry.md) records the observed PR499 attempt and required fresh-selector evidence.

## Planning history preservation

The PR #468 base integration grew `Documentation/Planning/Links.json` to 160,024 bytes.
That exceeded the unchanged 160,000-byte complete-source limit in the reviewer process.
The canonical blocker now links this source for historical observations and retains its unfinished verification and project-access requirements.
The exact preceding value for task `DecodingPrCodeql` is preserved below.

```json
{
  "Id": "DecodingPrCodeql",
  "Blocker": "PR467 and child514 are merged; accepted main32d8c3821b75b0e9fafede72fca0f4ab6b4b735e contains replacement enforcement. All five analyses and five native uploads, PR CodeQL result and CI Agg passed for0f3038749f914fb4d9d446c1e364abf505513b73; managed setup readback is not-configured after authorized activation. PR466 merged into main as179d35c4111fa27165e63144b8d0612d97cccef6 after current-head approval and complete native queue acceptance. The accepted C#1.9.2 query repair awaits whole-workflow PR499 verification; failed-job retries retained the old successful selector output. Native project sync unavailable without read:project"
}
```

The [failed process check](https://github.com/TryUniCAD/Kit/actions/runs/47554569849/job/145781736154) recorded 74 passes and one incomplete-input failure.
Source limits, review budgets, generator behavior, task ownership, dependencies, scope links, and assertions remain unchanged.
Current-head reviewer process compatibility still requires a successful remote execution.
