# Reader and writer swarm delivery

## Behavior and scope

The implementation run `reader-writer-20261201-01` coordinates three independent work packages.
The [automation register](../../Reference/Research/AutomationSteps.md#a16-readerwriterswarm-reader-and-writer-implementation) records their owners, dependencies and exit conditions.
The [conversion backlog](../../Maintenance/ConversionBacklog.md#b08-readerwriterswarm) links the shared delivery.

SOLIDWORKS and Fusion workers own separate adapter changes.
A third worker owns shared conversion and native verification changes.
Each worker uses three direct subagents on `gpt-6.2-sol` with medium reasoning.
Every repository-changing agent uses an isolated worktree.

## Usage and coordination

Refresh the implementation PR and its owning evidence before taking follow-up work.
Preserve existing delivery ownership.
Record capture, decode, semantics, writing and native acceptance separately.
Use the existing research controller for exclusive vendor-resource leases.
The shared worker's native owner coordinates these resources for this run.

Update each task with its delivery PR, actual head and verification evidence.
Regenerate the planning views after changing the owning sources.
Use the existing shared merge-queue suite for integration and acceptance.

## Limitations

This record does not implement a CAD adapter or qualify a conversion direction.
Full lossless, parametric reading and writing remain subject to every CAD success criterion.
Measured subsets do not qualify arbitrary features, inputs or versions.
Production conversion must use no donor data or CAD runtime.
Implementation authorization does not authorize queue enrollment or merging.

Native project synchronization is unavailable through the connected GitHub tools.
The local GitHub CLI is not on the active shell path.
Repository claims remain explicit; no project update is claimed.

## Verification

The coordinator refreshed all available pull-request pages on 2026-12-01.
The collision snapshot retains fresh states and exact head/base revisions for its recorded deliveries.
The existing Python 3.14.6 interpreter generated all nineteen planning views.
The initial locale-dependent freshness check reported eight stale views.
Explicit UTF-8 mode resolved the mismatch; regeneration and freshness checks passed.
The [UTF-8 mode gotcha](../../Gotchas/Research/Planning/PlanningBuilderUtfMode.md) records the workaround.
Prettier 3.10.1 accepted all seven edited source files, and the whitespace check passed.
PR CI, configured review and merge-group acceptance remain separate pending gates.
Rendered and narrow-viewport documentation review remain unverified.
No new CAD application acceptance is claimed.

## Consolidated delivery and compatibility

The active packages are [shared PR #437](https://github.com/TryUniCAD/Kit/pull/437), [SOLIDWORKS PR #440](https://github.com/TryUniCAD/Kit/pull/440) and [Fusion PR #441](https://github.com/TryUniCAD/Kit/pull/441).
Superseded PRs #438 and #439 are closed after exact Git-blob preservation checks.
The user authorized pushes and requested larger coherent commits.
No merge, queue enrollment or auto-merge is authorized.
The user's later instruction limits further automated review requests to necessary use; reviewer configuration and repository protections remain unchanged.

The [compatibility record](../../../re/automation/Acceptance/ReaderWriterSwarm20261201/Compatibility.json) pins three implementation heads, the composed source tree and report hash.
All 137 selected real SDK, CLI, registry and comparison integration checks passed in 263.29 seconds on native Windows.
No source conflict occurred, and the composed tree stayed unchanged through verification.
The [compatibility refresh](ReaderWriterCompatibilityRefresh.md) adds constrained-solid and profile-publication coverage on the newer three-way composition.
All 152 selected checks passed, and the original 137-check evidence remains unchanged.
Neither result establishes a merged revision, general native writing or cross-format acceptance.

The coordinator independently matched the four raw Fusion cuboid stage hashes and normalized receipt against the committed run record.
That result covers one exact same-format candidate and its independently driven height edit.
The exact SOLIDWORKS candidate `29b581feaf693b2a5e38e2f8bac70d2f3ab2b7f3f4f56be104e64701e0c0a62a` passed width and height edits, restoration and fresh reopens in ten normally exited stages.
Its four saved states were checked with pinned SDK `c0a401a607759fb0c2589647c2a22af65ebb7ce1`.
The coordinator inspected the [committed lifecycle report](https://github.com/TryUniCAD/Kit/blob/0be0305a60a69158c356b9ba5718206172cfec7d/re/solidworks/measurements/2026/P03WidthHeightLifecycle.json); this does not transfer acceptance to the newer history-owner archive or current production SDK.

Fusion PR #441 at `5cde3c1df2a4cb9ec84dd1699aa7adc31a389c06` records a [direct-owned circular constructor](https://github.com/TryUniCAD/Kit/blob/5cde3c1df2a4cb9ec84dd1699aa7adc31a389c06/re/Fusion/SourceFreeSpanEdit/DirectOwned.md).
Six offline candidates and three independently frozen requests exercise model-only generation, strict SDK/CLI inspection, exact parameter ownership and refused public export.
Native lifecycle and material measurements for those bytes remain pending.
The [expanded verification entry](ReaderWriterVerificationExpansion.md) retains the 188-case run, both missing-dependency failures and the successful isolated retry without relabeling them as one green run.
It also pins the later 17-case preparation repair after the coordinator reproduced a signed-zero source-value change.
The [owning task records](../../Planning/Links.json) now distinguish implemented preparation and measured subsets from pending material, configuration, source-extension and full writer qualification.
Only the three active package PR rows were refreshed at this checkpoint; other PR observations retain their earlier recorded revisions.
Broader native probes, complete source preservation, additional held-outs and required approval remain unfinished.
