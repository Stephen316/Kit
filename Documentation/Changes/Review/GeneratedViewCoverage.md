# Exact reconstruction for generated planning views

Task `ReviewerViewCoverage` extends the existing trusted reconstruction path to `DependencyTiers.svg`, `Gantt.svg`, `Gantt.html`, `Tasks.md` and `Manifest.json`.
The two existing BoardData outputs retain their current behavior.
These views can otherwise be omitted when complete source collection reaches the encoded context limit.

Coverage requires the same trusted default revision, matching merge base, unchanged generator and remaining dependencies, and fully supplied changed inputs.
The host rebuilds the before and after output and compares the actual bytes with both Git objects.
An eligible filename or matching hash alone does not establish coverage.
Tampering, symlinks, stale bases, unsupported inputs and generator changes retain partial coverage and block automatic approval.
The source count, source byte limit, encoded context limit, score threshold and approval gates remain unchanged.

This bounded extension does not include PR #409's source retention implementation.
It does not close the parent `ReviewerCoverage` feature or claim native CAD acceptance.
The shared-suite process scenarios exercise real Git objects, the production context CLI and the unchanged default generator.
At candidate `c0d50ee691b72b30775e4a55680f13cebb3b9650`, Python 3.14.7 passed all ten process checks in 88.26 seconds.
The three new cases establish exact reconstruction under budget pressure and rejection of tampered and symlinked output.
The seven existing cases retain their checks for altered generators, unsupported inputs and stale bases.
Restoring only the original two-path eligibility list makes the new positive pressure scenario fail with incomplete coverage in 15.01 seconds; the repaired list was restored afterward.
Black, explicit Ruff, steering, strict Mypy and Pyright passed for the affected code, with the existing three Pyright configuration notices unchanged.
Planning generation and freshness passed with the locked environment.

An independent real-generator run rebuilt the three omitted views on PR #409's base `8e6feaca7855b83d9b916168739249e0e69d2ff4` and head `6d0b5ef0eaf6b7d86711422e63f6946a27efa4ac`.
It checked 28 dependencies, found only the two supported planning inputs changed, ran both builds successfully and compared all six resulting byte streams directly with their Git objects.
The [retained receipt](GeneratedViewReconstruction.json) records byte counts and hashes after those comparisons.
The live default branch still matched that base when checked during this task.
That independent execution does not establish bot input coverage, native approval or deployment.

Owner: jdharcourt. Agent: T3 Code Codex session `d4a0abca-0c36-4016-86a6-6e5046edcfe1`, gpt-6.1-sol high. Runner: OpenAI.
Branch: `t3/unified-cad-pr-review`. Dependencies: existing `ReviewerCoverage` infrastructure and the separately owned queue repairs in PR #413.
Status: active. Exit: exact byte reconstruction and refusal scenarios, current-head CI and configured approval.
Native project synchronization is unavailable because the available credential lacks project scopes.
Remote CI, review, native queue acceptance and protected deployment remain separate pending stages.

The first current-head review on `1f57a328cdeb0c14790c9b1207df82cc741c4538` reported incomplete coverage of `Tasks.md`, missing unchanged `BuildProof` context and missing shared-suite collection evidence, with no concrete introduced defect.
All 69 PR checks later passed on that revision; the native report remained neutral and no approval was established.
The follow-up keeps the trusted-base historical PR inventory unchanged and links the [bounded live observation](../../Planning/ViewReviewObservation.json) from the owning task.
The superseded observation remains pinned by exact revision rather than restamping the global inventory.
The PR description supplies unchanged proof helpers and the actual collection evidence separately from execution or queue acceptance.
Source and test code are unchanged from the tested candidate; current-head remote CI, configured approval, native queue acceptance and deployment remain required.

The complete unfiltered suite collected 8,224 tests on Python 3.14.7; the captured collection completed in 6.83 seconds.
The existing `tools.TestShards.PlanShards` process then allocated all 8,224 cases across seven shards with no reused outcomes.
Each of the three new view scenarios appears exactly once in that actual plan.
The [collection and allocation receipt](GeneratedViewCollection.json) records commands, counts, scenario assignments and limits.
The workflow's existing complete-suite collection and planner commands remain unchanged.
This verifies scheduling through the shared planner, not complete-suite execution or native merge-group acceptance.

A separate production CLI replay at candidate `95fd2773d4e1110d0d52f99271744fee9376179c` used the unchanged default-branch reviewer at `8e6feaca7855b83d9b916168739249e0e69d2ff4`.
It returned complete coverage with zero omissions in 885,924 encoded bytes; the earlier `1f57a328` input retained the `Tasks.md` omission under the same description.
The collection receipt retains both context results and their limits; this local Git-derived request is not a byte-identical hosted request or native approval.

PR #413 merged as `638f5dadba5fcb9d540c06f1917916e84db5adb5`.
This delivery integrates that base while retaining its canonical path validation, review gates and deployed-runtime records.
Generated conflicts are rebuilt from the merged source inputs with the unchanged generator.
Earlier process and context receipts remain bound to their recorded revisions; the integrated head requires fresh checks and native review.

The integrated reviews identified two additional omissions: PR #398 review6103646880 omits Manifest.json, and PR #409 review6103650922 also omits Gantt.html. Both outputs now use the same unchanged exact reconstruction proof. New real process refusal cases alter each output after generation. The existing revision-bound receipts retain their earlier scope; revision-bound expanded pressure and refusal verification is recorded below.

At `21db2924958c1fc0ebf3ba0c445fbeb0f9c9aeb4`, the five expanded view-pressure/refusal scenarios passed in 95.23 seconds and the seven existing scenarios passed separately in 58.16 seconds.
The real status-change fixture changes all supported views without changing unrelated dependency Markdown, so pressure exercises the seven eligible outputs together.
An earlier task-addition fixture also changed unrelated Markdown and did not isolate that contract; its failed checks were not accepted as successful verification.
Full shared collection/planning retained 8,241 cases across seven shards, including all five new-case identifiers exactly once without reuse.
The reconstruction receipt now also retains actual before/after byte comparisons for the manifest on PR #398 and the HTML/manifest outputs on PR #409, using accepted base `638f5dad` and unchanged generator/dependencies.
Black, Ruff, strict Mypy, Pyright and steering passed for the changed process harness; current-head remote checks and review remain separate pending gates.

Restoring only the earlier five-path eligibility list makes the new positive pressure scenario fail with incomplete coverage in 21.70 seconds. The seven-path implementation was restored afterward.

Additional exact rebuilds used Python 3.14.7, accepted base `638f5dadba5fcb9d540c06f1917916e84db5adb5`, the unchanged trusted generator and all 28 dependencies. Both builds exited zero. Each before and after byte stream was compared directly with its corresponding Git object; all comparisons were equal. Only the listed supported planning inputs changed.

| proposed head                              | output          | before bytes / sha256                                                     | after bytes / sha256                                                      |
| ------------------------------------------ | --------------- | ------------------------------------------------------------------------- | ------------------------------------------------------------------------- |
| `678a8a66b7971442e76202e9aa029a19b370bd8a` | `Gantt.html`    | 9203 / `d4aa0e6eb136ffbd06b4527d8e6d3e5a56e469225db819caf7855649e06bbf9b` | 9385 / `7a4ff20f2a838c7c2d9d2dd058e3db430ef79597f11e268ad52214ffbf1bea7e` |
| `678a8a66b7971442e76202e9aa029a19b370bd8a` | `Manifest.json` | 2027 / `34af59072ee116f82d99c14fc515711d4dc7569532a42a03f29c7cebddf05c87` | 2027 / `da9231b4b1ee6501471a7fa2f2431edd2411f8fc64d2877cb19b120b986548c1` |
| `151265849ffd7ffedacc7f91294b426d2c032395` | `Manifest.json` | 2027 / `34af59072ee116f82d99c14fc515711d4dc7569532a42a03f29c7cebddf05c87` | 2027 / `bf9ee7c423bd52127297234253fb26882f18e915789f129db5eeee9470c92412` |

PR #398 merged as `e6c899a0821977f34f7168ac04a731eee63a6144`. This follow-up integrates its planning import receipts and rebuilds the three generated conflicts from the merged inputs. Production reconstruction code and process scenarios are unchanged from `beeec11b550572fd3f6186a715f45e0f573ec76f`. The earlier review request stopped before model execution because the live base changed after selection; its failed report is not a new source finding. Earlier verification remains bound to its recorded revisions; fresh remote checks, review, native queue acceptance and deployment remain pending.

The accepted queue deliveries #364, #382 and #366 advanced main to `5a566e4e066d7cf606f6e8568b2515acc91f2ea2`. This follow-up integrates that revision so the trusted review base and merge base match. The reconstruction eligibility code and its process scenarios are unchanged from `8432215b48678be67c251cbd3ea4e8c1b5c6c433`; the accepted deliveries retain their own source and evidence. Native review and queue acceptance remain pending.

At integrated candidate `74794a17db99d7aec59eec015baaeb7430601615`, all twelve real reconstruction and refusal process cases passed in 163.31 seconds on Python 3.14.7. Locked planning generation and freshness passed against the accepted queue base. Later observation formatting and this evidence paragraph do not alter production reconstruction code or scenarios; current-head remote CI, native review and queue acceptance remain pending.

This follow-up integrates current main `da6ff081ae54bd782ab47ff19588c6e883993b0c` and regenerates planning output from its sources.
The reconstruction implementation and scenarios remain unchanged.
The prior merged output retained stale source-line metadata and source hashes; regeneration refreshes those recorded values.
Current-candidate process verification, remote CI and native approval remain pending.
