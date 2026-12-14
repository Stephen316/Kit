# Reader and writer failure correction

Failed `EncoderRoundTrip.Command` reader and writer runs can dispatch approved codec corrections automatically.
Use `--codec-repair-plan PATH`, or install the plan at `~/.kit/desktop/ReaderWriterRepair.json`.
The catalogue repair profile remains separate.

The plan contains `schema: 1`, the approved Git `base`, and one or two `repairs` entries.
Each entry contains absolute `request` and `store` paths, `request_sha256`, `job`, `receipt`, and a pinned qualification `image`.
The request uses the existing `CodecPatch` contract: tracked format evidence, approved modules, and independent held-out measurements.
Authorize each `reader` or `writer` contract once.

After a failed or incomplete result, the dispatcher retains that diagnostic and generates the approved correction.
The existing promotion path validates the inference receipt, checks donor replay patterns, and evaluates independent cases without CAD.
The failed result supplies diagnostic context only. It cannot replace independent format evidence or qualification expectations.

Results live in `OUTPUT/CodecCorrection/Result.json` beside the generated patches and pinned request copies.
A blocked correction keeps its reason. Successful offline qualification records `awaiting_native_acceptance`.
The original failed batch remains failed. Without an authorized deployment plan, the dispatcher retains its patch and awaits native acceptance.
Native application measurement gates candidate activation. Ordinary PR review remains required before repository integration.

For saved results, run `python re/automation/EncoderRoundTrip/CodecCorrection.py --result RESULT --plan PLAN --output OUTPUT`.
Use output outside the checkout. Retained correction directories cannot be overwritten.

## Verification

Source inspection confirms dispatch from both ordinary round trips and desktop batches.
No model requests, CAD runs, offline qualification, or production acceptance were executed during implementation.
Process regression coverage exercises the saved-result command and rejects unapproved source revisions before model execution.
The repository formatter excludes the research tree by configuration.

## Isolated candidate deployment

The correction plan can include `deployment` with these fields:

- `source`: a tracked relative source path
- `source_sha256`: its approved digest
- `template`: an absolute installed SOLIDWORKS template path
- `template_sha256`: its approved digest
- `depths_mm`: two to sixteen distinct positive trial depths
- `native_ready`: explicit permission to use the available native oracle

All offline corrections must pass before preparation. Patches retain their qualified digests.
Preparation creates a separate `codex/reader-writer-candidate-*` worktree and commit under the host worktree directory.
It preserves the deployed checkout. Existing candidate directories cannot be overwritten.
With `native_ready: false`, the gate retains `Deployment.json` and awaits native acceptance.
With `native_ready: true`, it runs the ordinary desktop acceptance batch with one worker and three infrastructure attempts.
Nested correction is disabled within that acceptance process.

Activation requires every planned trial to pass, healthy controls, unchanged sources, and complete native semantics without gaps.
The candidate revision and clean worktree must remain unchanged throughout the run.
Each native detail digest must match its report.
Only then does `ActiveCandidate.json` identify an accepted checkout, revision, source and installed template.
The correction result records `completed` and `native_acceptance: established` for that measured candidate.
The original failed batch remains failed. The continuous controller must seal that failure before switching to the accepted checkout.

This path has not yet been executed against a live candidate. Missing independent contracts or an unavailable oracle remain blockers.

## Deterministic failure inference

A repair entry can replace `store`, `job` and `receipt` with `inference_feature`.
The selected reviewed feature route must match the request's approved scope and require no native experiment.
The dispatcher records the actual failure digest, provisions a private A03 store, and runs the existing deterministic inference supervisor.
The registry permits only offline inference and rescan workers. Model and application dispatch remain disabled during inference.
Only a completed, independently supported assessment receipt can proceed to codec generation.
Unmapped scopes, missing pinned corpus objects, unsupported hypotheses and incomplete assessments remain explicit failures.

The supported routes currently cover the reviewed rectangle and blind-boss inference scopes.
These routes analyze their pinned capture corpus. They do not automatically infer arbitrary new feature grammars from a failure message.
Native candidate acceptance must still exercise the approved failed input family before activation.

A live deterministic intake ran against the retained unresolved catalogue on 2026-12-07 at source `74570d6eec694bff862322d44a0fa62cd87a2171`.
All nine P03 assessment/rescan jobs completed. Promotion refused the refuted signed-depth scalar hypothesis and missing independent holdouts.
The [direction-owner gotcha](../../../../Gotchas/Research/Encoder/SignedDepthNeedsDirectionOwner.md) records the exact receipt and next evidence requirement.
This is exercised refusal evidence, not completed writer correction or native acceptance.

## Offline writer candidate qualification

A bounded SOLIDWORKS writer contract can set `writer_stage: research_candidate`.
This uses the existing research constructor inside the same isolated, network-disabled qualification container.
Only the four pinned constructor and prepared-input helpers accompany the production source snapshot.
The constructor derives the candidate from its source model and retains the existing no-external-input synthesis audit.
An unchanged reference decoder then checks the held-out semantic expectations.
The public writer's exact native publication guard remains unchanged.

This explicit research stage avoids requiring native publication evidence before an unmeasured candidate can reach its native qualification trial.
Offline candidate agreement does not establish vendor loadability or usability.
Candidate activation still requires the separate native gate for the original failed source.

Candidate worktrees use sparse runtime selection rather than checking out the full research corpus.
The selection includes production code, the CLI, trusted automation, the approved source and each generated patch path.
Preparation measures tracked runtime bytes and requires an additional 64 MiB free-space reserve before creating the candidate.
A disk shortfall blocks preparation without deleting existing worktrees or evidence.

The research writer stage also accepts pinned prepared-neutral JSON inputs through the existing canonical writer-input validator.
The validator rejects retained byte payloads and binds the complete typed model identity.
This preserves the native cold-source reconstruction guard while permitting independently measured neutral models to qualify a constructor.
Prepared inputs are qualification data, not vendor corpus samples for inference.

Qualification stages each candidate and its unchanged reference into a disposable local image before execution.
This avoids repeated Windows-mounted source metadata operations during Python imports.
The image starts from the exact pinned runtime and contains only the two source snapshots.
It remains read-only during qualification, preserving the reference decoder against candidate writes.
Source preparation and execution share the existing 120-second deadline.
The helper removes only its own stopped preparation container and temporary image after execution.

The [prepared-writer smoke receipt](../../../../../re/automation/Acceptance/ReaderWriterCorrection20261207/PreparedWriterProbe.json) pins revision `2c47fcd532b0252b342b2486c59e0c147bc91d28`, both neutral inputs, independent native measurement records and the rebuilt locked runtime. Two unchanged-candidate probes passed native-measured depth and volume comparisons at 12.31 mm and 18.73 mm, with no network or CAD runtime. The parent image remained available after both disposable source images were removed. This validates probe execution and image custody; it does not demonstrate a proposed patch, full promotion contract, candidate deployment or fresh native acceptance.
