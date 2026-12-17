# Run deterministic research with Kit

## Resume repairs that need evidence

Saved repair results publish a pinned evidence request handoff when a proposal needs more evidence. Admit its private descriptor into the persistent investigator, acquire source and non-source tool receipts, then use `retry_repair`. The same ledger retains prior reservations and charges new retries. See [configuration, process verification and limits](../Changes/Research/Investigator/AutomaticEvidenceRepairLoop.md).

## Bind local loader queries to an investigator

Prepare the separate local loader capability and keep its binding, key and raw artifacts outside Git checkouts.
Choose the module from the intended capture application's registered release and verify its signing identity and digest.
Add the private `loader` descriptor to the investigator profile: `root`, `revision`, `binding`, and `binding_sha256`.
Use the prepared research environment with its locked numerical dependency group and Windows supervision extra.
Catalogue-backed startup rejects missing numerical support before changing campaign state or reserving an AI call.

For initial loader admission on an existing campaign, use a checked controller upgrade with `--upgrade-from` and `--admit-loader`.
The admission value is the canonical SHA-256 digest of the complete descriptor, using `Investigator.Storage.digest`.
Preserve the campaign directory, native executor, evidence descriptors, objective, authorization and shared model ledger.
The CLI rejects invalid or unapproved admission while preserving the previous manifest, status and charges.
Checked upgrades carry recent sanitized research history; current runtime facts override obsolete availability statements.

The model's `loader_query` argument is a fixed query enum.
The trusted host independently authenticates the result and hashes retained raw and snapshot artifacts before returning a public payload.
The current query surface supplies static inventory facts. Field tracing, decoder qualification and native acceptance remain separate.
See [configuration and measured evidence](../Changes/Research/Investigator/AuthenticatedLoaderQueries.md).

For native reader failures during capture-priority operation, opt in to `--tooling-repair`.
See [native report recovery](../Changes/Research/Readers/Catalogue/NativeReportRecovery.md) for source sharing, isolated verification, retained replay and cumulative call limits.

When capture-priority runs share `--repair-state`, the background queue waits for its existing owner without holding native capture.
See [shared repair ownership](../Changes/Research/Supervisor/Catalogue/Scheduling/SharedRepairLockWaiting.md) for waiting status, pause/resume and source-pin checks.
For typed SOLIDWORKS revolution authoring, see [explicit axis selection](../Changes/Research/Operations/RevolveAxisSelection.md).
The correction requires native acceptance before an incident can be reported as repaired.
For capture guard host records, see [the five-to-three fallback policy](../Changes/Research/Operations/CaptureHostFallbackLadder.md).
For the scoped shutdown and circle-fix deployment, see the [combined capture pin](../Changes/Research/Workers/SolidWorks/Operations/CombinedCapturePin.md).
Its receipts keep the active cohort on its original revision and select the combined revision only for fresh cohorts and refills.

## Purpose

For retained sketch qualification diagnostics, use the
[offline sketch procedure](../../re/automation/Acceptance/SketchPromotion/README.md).
It executes a trusted pinned decoder on declared discovery inputs and records
repeatable refusal facts. It does not qualify portable semantics or native acceptance.

Run PR #94's pinned readers, corpus, durable controller, and configured supervisor through the installed `kit` command.
The CLI delegates to existing implementations and preserves their evidence contracts.
Users do not write Python imports or scripts.

For multiple local instances, use the [shared research queue](../Reference/Research/SharedResearchQueue.md)
to submit revisioned requests to one controller and supervisor.
Existing private catalogue runs retain their own stores unless their jobs are explicitly submitted through that endpoint.

For bounded SOLIDWORKS and Fusion reconstruction, use the [encoder round-trip workflow](../Changes/Research/Encoder/EncoderRoundTripPipeline.md).
It persists neutral JSON, generates reconstruction and depth-edited candidates, and records their runtime, hashes, and stage timings.
Attach native observations with the workflow's separate receipt command.
The manifest remains immutable and keeps native qualification pending.
Fusion candidate preparation uses the public SDKâ€™s unqualified generation mode and refuses dropped content, carriers or claimed native acceptance.
See [unqualified candidate generation](../Changes/Research/Encoder/Generation/FusionUnqualifiedCandidates.md); strict SDK and CLI publication still require exact native measurement evidence.
Receipt attachment writes a separate bound receipt; the format's measured SDK publication gate remains a separate step.

## Before you start

For bounded standalone SOLIDWORKS sketches, use the
[sketch capture builders](../Changes/Research/Builders/SolidWorksSketchCapture.md)
through the existing feature catalogue planner in qualification mode.
These builders require native authoring and reopen measurements before qualification.
SOLIDWORKS written-edit captures require a source pin containing the [lossless numeric JSON correction](../Changes/Research/Capture/WrittenEditRoundTrip.md).
The correction applies only to future cohorts on that new pin.
Preserve existing capture configurations, checkpoints and receipts; offline numeric replay does not qualify their native geometry.

Install a CLI revision from its source checkout with `uv tool install .`.
Use `uv tool install --python 3.14 .` when Fusion research is required.
The launcher uses the interpreter running `kit` and does not silently select another environment.
The equivalent module command is `python -m KitCli research`.
`python -m convert research` reports an error directing callers to these developer entry points.

Use `kit decode` for the installed production reader. `kit run --input` launches a discovery experiment in the research workspace of the selected checkout. See [SOLIDWORKS dimension provenance](../Changes/Research/Inference/SolidWorksDimensionProvenance.md) for how to interpret its strict decode.

Select a trusted checkout containing PR #94 and the corpus's pinned Git objects.
`--root` authorizes execution of that checkout's research code and SDK.
The wheel contains the SDK and CLI, not research fixtures or the `re/` workspace.
On Windows, the supervisor requires Windows 10 or newer, Python 3.14 or newer, and the locked `pywin32` development extra.
The selected checkout must advertise Windows CLI shutdown protocol 1.
An older or incompatible checkout is rejected before worker dispatch; update the selected `--root` checkout when prompted.
On Windows, reader, corpus, and controller commands wait for completion and return the tool's exit status.

The examples use `/path/to/KitPr94` for the trusted research checkout.
Replace it with its absolute path; the installed CLI checkout can be different.
Replace example output paths with unused directories that you own.
Preserve the original CAD files.

## Short workflow commands

The SOLIDWORKS `kit run --root CHECKOUT solidworks` entry point selects continuous catalogue execution when the checkout supplies the programme controller. Use `--directory OUTPUT` to select its saved run directory. The programme advances pending catalogue cases in hour-sized chunks and retains the catalogue ledger across pause and resume. See [continuous SOLIDWORKS programme controls](../Changes/Research/Encoder/Desktop/ContinuousSolidworksProgramme.md) for automatic continuation, native setup and the separate source/depth batch form.

Modern programme startup selects the private desktop SOLIDWORKS host and fresh-process native authoring by default.
Use `--offline` when you start a catalogue programme without automatic native authoring.
Use `--resume` to continue a saved programme in its original mode.
The programme rejects `--offline --resume`.
Explicit-root commands retain their saved-preset bypass.
See [native programme defaults](../Changes/Research/Encoder/Desktop/SolidworksProgrammeNativeDefaults.md) for host setup, explicit overrides and installation requirements.

From a trusted research checkout, run `kit run solidworks` or `kit run fusion`.
Saved presets retain precedence; an unconfigured command uses the selected checkout catalogue.
Results go to fresh directories below `~/.kit/Runs`.
Native host configuration and feature qualification retain their existing requirements.
Configure [native verification hosts](../Changes/Commands/Automation/AutomaticNativeHosts.md) for Windows, Linux, and macOS clients.
See [automatic workflow commands](../Changes/Commands/Automation/AutomaticWorkflow.md) for checkout selection and limits.

## Compare retained SOLIDWORKS reopens

Run the offline comparison from a clean research checkout with its locked
Python environment. Supply a trusted completed desktop run and the SHA-256
stem of its original single-case checkpoint. Repeat the checkpoint option
for additional distinct cases from that run. Use a clean committed SDK
checkout and an unused report path.

```sh
python -B re/automation/NativeAcceptance/CheckCatalogueReadback.py RUN --checkpoint SHA256 --reader-root SDK_CHECKOUT --output REPORT.json
```

Exit 0 records agreement on all selected fields. Exit 3 publishes a report
with differences or unavailable fields. Invalid evidence refuses comparison.
Keep the original absolute run layout, controller objects and native attempts
together. The command only reads saved measurements and does not launch CAD.
[Supported fields](../Changes/Research/Offline/Readback/CatalogueNativeReadback.md)
cover P02 circles, P03 blind bosses, [P01 rectangles](../Changes/Research/Offline/Readback/RectangleDrivingPairs.md)
and [midplane, offset-start and two-direction extrusions](../Changes/Research/Offline/Readback/CatalogueExtrusionReadback.md).
Unresolved evidence stays visible. The [circle timeline inventory](../Changes/Research/Offline/Readback/CircleTimelineInventory.md)
reports folder and display rows in addition to the modeling features.
Add `--require-inventory` to require the complete ordered tree for circles and
blind bosses. Read [measured feature progress](../Changes/Research/Offline/Readback/MeasuredFeatureProgress.md)
for the remaining work by scope. A match does not change board status or
grant native or portable acceptance.

## Compare decoded JSON exports

Use `kit compare SolidWorks Fusion` for two folders of decoded documents.
Reports go to a fresh directory below `~/.kit/Comparisons`.
The shortcut assumes millimeter geometry; declare other units with the unit flags.

For explicit research routing, run:

```sh
kit research --root . compare SolidWorks Fusion --unit mm -o NewComparison
kit research --root . compare --manifest /path/to/Pairs.json --unit mm -o /path/to/NewComparison
```

`SolidWorks` and `Fusion` are folders of decoded JSON. Files pair by matching relative paths.
Either folder can go first. The first is labeled left in reports and the second is labeled right.
Choose a new output directory for each run.
Declare the actual geometry units. Use `--left-unit` and `--right-unit` instead of `--unit` when the sides differ.
The command reads existing decoded JSON and reports every pair.
It copies the first folder's original JSON to `NewComparison/unified/` for each pair that compares equal at zero tolerance with no unresolved issues.
See the [comparison procedure](CompareDecodedDocuments.md) for pairing rules, reports and exit codes.

The [SOLIDWORKS radial operand check](../Changes/Research/Readers/SolidWorks/Readback/RadialOperandEvidence.md)
uses the typed circle binding to distinguish an interpreted operand from
its retained raw token in offline reader evidence.

## Keep a reader alive across requests

The SOLIDWORKS reader supports a resident offline session. The feature inventory session uses it automatically, keeping the same reader process across its sequential chunks. Use `kit research --offline --root CHECKOUT solidworks --session` for a controlled JSON-lines request stream. It initializes once, preserves per-request source checks and exits when input closes. See [the resident reader contract and verification](../Changes/Research/Readers/Sessions/SolidworksResidentReader.md).

`kit run solidworks` also shares one reader across its scheduled SOLIDWORKS rescans and native-authoring decode jobs.
Inspect `SolidworksReaderSession.json` in the run directory for process reuse and shutdown evidence.
Pause closes the reader, and resume starts a new invocation at the same required source revision.
An explicit supervisor pool pause or lost active worker stops that claim's reader. The same mailbox owner replaces it before executing another live claim; the lifetime report retains cancelled process identities. See [claim cancellation recovery](../Changes/Research/Readers/Sessions/ResidentClaimRecovery.md).
See [catalogue reader reuse](../Changes/Research/Readers/Sessions/SolidworksCatalogueResident.md) for its receipt, deadline and coverage boundaries.

## Decode committed inputs

Decode a pinned SOLIDWORKS part:

```sh
kit research --root /path/to/KitPr94 solidworks --asset re/solidworks/examples/.SLDPRT/example.SLDPRT --output /tmp/KitPinnedPart
```

Inspect `receipt.json` before using `document.json`.
Retain both files for subsequent research.
The reader selects committed Git bytes and verifies path, blob, size, SHA-256, and prefix.
The document remains unchanged SDK `CadDocument` serialization.
Research documents carry `kit.research_read_status: unqualified` in their existing metadata field.
The CLI refuses conversion of those marked documents, including marked nested components, before staging output.
Keep the marker and receipt; the CLI does not promote research results into qualified conversion inputs.
The separate receipt binds source, SDK, tools, options, hashes, and unresolved evidence.

For a pinned assembly, use the same single-asset command with an
`.SLDASM` path and add `--offline` immediately after `research`. The reader
uses verified part and assembly siblings for component links and nested mates.
`assembly_sources` records staged identities; `linked_sources` records loaded documents.
Missing-source flags and deferred nested links remain explicit.
See [pinned component links](../Changes/Research/Readers/Assembly/PinnedComponentLinks.md).

For several SOLIDWORKS parts, use a checkout with batch support.
Add `--batch` and repeat `--asset` for up to 1000 distinct pinned parts.

```sh
kit research --offline --root /path/to/KitPr94 solidworks --batch \
  --asset re/solidworks/examples/.SLDPRT/example.SLDPRT \
  --asset "re/solidworks/examples/Single Turbo Dual Overhead Cam V8 - KDP - 2024/CUBIERTA.SLDPRT" \
  --output /tmp/KitPinnedSwBatch
```

Batch `summary.json` lists the paths and their document directories in request order.
Keep each directory's `document.json` and `receipt.json` together.
One `--configuration` value applies to every part.
A failed pin or decode returns status `1` and publishes no batch.
The batch can write up to 4 GiB of documents and receipts.
Use fewer assets if the run exceeds this limit.
Omit `--offline` to request native verification for the complete batch.
Use `--batch` every time you intend to decode several SOLIDWORKS assets.
See [legacy SOLIDWORKS asset selection](../Gotchas/Research/Offline/LegacySolidWorksAssetSelection.md).

For Fusion, use Python 3.14 and select one or more committed assets:

```sh
kit research --root /path/to/KitPr94 fusion --asset re/Fusion/Study/thinextrudes-c1632bcb5efe/ordinary_rectangle_control.f3d --output /tmp/KitPinnedFusion
```

Repeat `--asset` for up to 1000 distinct inputs.
Fusion publishes `summary.json` and separate document/receipt directories for decoded assets.
Exit status `3` means a published run contains rejected or reader-error outcomes.
Inspect every outcome before interpreting the batch.

Use `--manifest PATH` for another supported manifest.
SOLIDWORKS also accepts `--configuration NAME`.
Fusion `--allow-partial` means strict-first decoding with explicit fallback, unlike inspection's forced `--partial` reader mode.
Set `--root` once before the tool name; forwarded root overrides and their abbreviations are rejected.
Use `kit research --root /path/to/KitPr94 fusion --help` for the authoritative reader help.

Expected result: the existing reader publishes its normal artifacts or reports its existing failure.
Successful receipts do not establish portable completeness or native conversion acceptance.

The [Fusion saved cuboid binding procedure](../Changes/Research/Encoder/SavedState/FusionSavedParameterBindings.md) uses a persisted semantic request to verify parameter names, order and feature ownership.
Run this offline research procedure from a checkout. Its result has no direct Fusion application verification.

The [named-camera procedure](../Changes/Research/Encoder/SavedState/FusionSavedNamedCameras.md) extends the request with the ordered cameras of this saved cuboid scope.

The [configuration procedure](../Changes/Research/Encoder/SavedState/FusionSavedConfigEnvelope.md) preserves the optional empty configuration pair and its member order.

The [authored material procedure](../Changes/Research/Encoder/SavedState/FusionAuthoredMaterialProperties.md) adds mechanical, thermal and finish data to the typed cuboid request.

The [distinct appearance procedure](../Changes/Research/Encoder/SavedState/FusionDistinctMaterialAppearances.md) adds independently editable body and physical aspect finishes.

The [blind-boss audit](../Changes/Research/Solidworks/BlindBossDecodeAudit.md) records an executed offline scope and its limits.
Offline readers decode existing native files without launching CAD applications.
Archived application measurements support replay checks, not fresh vendor acceptance.
The run saves decoded documents and receipts without committing files or promoting production support.
Use the [codec patch procedure](#export-a-qualified-codec-change) to propose a corroborated reader change.

The installed CLI automatically requests native API verification after decoding.
Use `kit research --offline --root /path/to/KitPr94 solidworks ...` for offline decoding.
The offline option also supports Fusion and must precede the tool name.
Offline runs preserve reader exit codes and artifacts without contacting a native API.
Native verification remains pending, and vendor acceptance is not established.
Read `NativeVerification.json` for the application observations and case comparisons.
The [ten-run SOLIDWORKS campaign](../Changes/Research/Automation/SolidWorksSerialTen.md) records independent native construction and cold-part writer verification separately.
Its fixed-model regression scope does not establish project-driven job selection or wider conversion qualification.
An unavailable API returns status `4` with instructions for the local machine.
Failed or invalid native verification returns status `5`.
Fusion decoding failures retain status `3`.
The original decoding artifacts remain available after a verification failure.
Older trusted checkouts also retain their decoding artifacts when they lack native verification support.
The launcher reports that verification was not performed and returns status `4` after successful legacy decoding.

For SOLIDWORKS, use Windows with its licensed registered COM API and `pywin32` in Kit's Python environment.
For Fusion, run `kit research --root /path/to/KitPr94 api enable fusion`.
Run KitVerify once and select **Run on Startup** in Fusion **Scripts and Add-Ins**, then close Fusion.
Kit starts fresh verification sessions automatically.
Close existing vendor sessions before verification.
See [automatic native reader verification](../Changes/Research/Automation/AutomaticNativeReaderVerification.md) for checks, scope, and current limitations.

## Manage durable research jobs

The corpus and controller retain their existing commands:

```sh
kit research --root /path/to/KitPr94 corpus check --manifest /path/to/KitPr94/re/automation/Corpus.json
kit research --root /path/to/KitPr94 controller --store /tmp/KitResearchState init --max-running 4
kit research --root /path/to/KitPr94 controller --store /tmp/KitResearchState status
```

Use `controller --help` for evidence binding, batch submission, claims, lease renewal, and result submission.
The CLI preserves stale-lease status `3` and the controller's integrity checks.

The attribution migration preserves the original capture lineage contract and Fusion outcome baseline.
Capture intake reports the original and current input identities plus the four reviewed text migrations.
Other content, mode, roster, or native-asset changes still fail validation.
The Fusion census reports its historical and current manifest hashes separately.
Only the documented metadata-only hash pair is accepted across that migration.
See [attribution queue repairs](../Changes/Ci/AttributionQueueRepair.md).

## Run configured sessions

Prepare an actual runner registry and `Supervisor.json` with the [supervisor guide](../Reference/Research/ResearchSupervisor.md).
Use only trusted configuration and runner programs.

```sh
kit research --root /path/to/KitPr94 supervisor --config Supervisor.json submit Batch.json
kit research --root /path/to/KitPr94 supervisor --config Supervisor.json run --idle-seconds 30
kit research --root /path/to/KitPr94 supervisor --config Supervisor.json status
kit research --root /path/to/KitPr94 supervisor --config Supervisor.json pause decode --reason "operator hold"
kit research --root /path/to/KitPr94 supervisor --config Supervisor.json resume decode
```

Retain supervisor standard error together with its event output.
The controller records recovered SQLite contention and terminal SQLite error text there.
See [contention recovery](../Changes/Research/Controller/SqliteContentionRecovery.md) for transaction boundaries and retry limits.

The supervisor owns pools, claims, leases, retries, restart fencing, and configured worker dispatch.
On Linux and macOS the CLI starts a separate research session and owns signal handling before spawning it.
Interrupt, termination, hangup, quit, and user signals are forwarded; terminal suspension stops both launcher and child, and continuation resumes the child.
Startup signals wait for the child reference, and continuation cancels a queued suspension.
It waits for cleanup, preserves output and exit statuses, and terminates with the child's signal when that child is killed.
On Windows, the supervisor launcher creates a separate console process group.
It forwards handled interrupt, termination, and break signals as `CTRL_BREAK_EVENT`, then waits for supervisor cleanup and preserves its exit status.
The supervisor handles that event through its normal shutdown and worker settlement path.
Console-event forwarding requires the launcher and supervisor to share a Windows console.
Ordinary Windows reader and controller commands retain their existing wait-for-completion behavior.
An uncatchable launcher kill cannot be forwarded; use the existing research lease and recovery controls after forced termination.
Supervisor contention retains status `4`.

No production decode runner or model-provider registry is supplied by this bridge.
Models remain disabled by default.
To request GPT-6.2-Sol advice automatically on inference stalls, add `--codex-on-stall` to the supervisor's `run` command. See [automatic decoder advice](../Changes/Research/Advice/AutomaticDecoderAdvice.md).

The separate [Codex advice command](../Changes/Research/Advice/CodexFallback.md) can watch an approved parked inference job.
It uses the local Codex login and writes proposals for independent verification.
Application workers remain separate isolated research oracles.
See [session output lifetime](../Gotchas/Research/SupervisorSessionOutputLifetime.md) before implementing a persistent decode runner.

## Identify an input by content

Run `kit run --root . auto --input /path/to/unknown --directory /tmp/KitUnknownRun`. The [content-driven input mode](../Changes/Research/Inference/IdentifyResearchInput.md) accepts an extensionless file, probes for native Fusion and SOLIDWORKS containers, and inspects standalone ASM geometry.

## Run a CAD catalogue with optional advice

For a repeated catalogue setup, configure [saved run defaults](../Changes/Commands/SavedRunDefaults.md).
Then use `kit run solidworks` or `kit run fusion` for the configured format.
The installed executable reads the private defaults directly.
Each new catalogue run gets a unique output directory.
Explicit options override defaults; explicit `--root` bypasses the preset.

Use a clean checkout with the catalogue runner and install Kit from that revision with
`uv tool install --python 3.14 .`. Obtain [Fusion Catalog.sqlite](https://github.com/TryUniCAD/Kit/pull/163)
or [SOLIDWORKS FeaturePlan.json](https://github.com/TryUniCAD/Kit/pull/164).
Choose an unused output directory outside the checkout.

```sh
kit run --root . fusion --catalogue /path/to/Catalog.sqlite --directory /tmp/KitFusionRun --advisor codex
kit run --root . solidworks --catalogue /path/to/FeaturePlan.json --directory /tmp/KitSolidworksRun --advisor codex
```

| Options                                       | What runs                                                                        |
| --------------------------------------------- | -------------------------------------------------------------------------------- |
| `--advisor codex --auth login`                | Installed Codex CLI with saved sign-in. Run `codex login` first if needed.       |
| `--advisor claude --auth login`               | Installed Claude Code CLI with saved sign-in. Sign in through Claude Code first. |
| `--advisor codex --auth api`                  | Installed Codex CLI with `CODEX_API_KEY` or `OPENAI_API_KEY`.                    |
| `--advisor claude --auth api`                 | Installed Claude Code CLI with `ANTHROPIC_API_KEY`.                              |
| `--advisor ollama --auth local --model MODEL` | Ollama at `127.0.0.1:11434` with an installed local model.                       |

Cloud providers default to login mode. Integrated Codex advice uses `gpt-6.2-sol` with medium reasoning. Use `--model` to override the model. The Claude CLI selects its configured model when no override is given.
For Ollama, start the server with `OLLAMA_NO_CLOUD=1` and supply an installed model tag.
With `--input`, a [file-level stall](../Changes/Research/Inference/FileStallExperiments.md) can use one advice call even when the catalogue has no parked worker job. The remaining call budget is available to the workers. See `FileExperiments.json` for local control replays when an applicable experiment exists.

Omit `--advisor` to run deterministic research alone. Advice requires macOS or Linux.
Use `--advice-calls N` to set the limit for the batch. The default is four calls.

Kit reserves 4096 MiB of available memory for the system during the offline stage by default.
Use `--reserved-memory-mib 1024` to reserve 1 GiB, or `--reserved-memory-mib 0` for zero reserve.
An explicit value applies to every supervisor stage started by this batch.
Kit still requires enough available memory for each worker's estimated demand.

Kit runs mapped scopes sequentially in prerequisite order.
Each scope's assessment depends on all jobs from the preceding scope.
Kit automatically runs independent offline jobs within a scope in parallel when memory and CPU are available.
Small compatible rescans can share one worker process in groups of up to four files.
Each file retains its own result and receipt.
Use `--workers N` to cap the number of offline workers.
Set `--workers 1` for a serial offline run. Native capture workers follow their own supervisor configuration.

With a configured native worker, a reviewed capture can start while independent offline jobs run.
The capture still needs its prerequisite assessment and a licensed application session.
Once the application owner has prepared its worker, use `--native-ready` to allow dispatch.
See the [catalogue native handoff](../Changes/Research/Controller/DeterministicInference.md#run-both-complete-catalogue-inventories).

Kit shows active workers, queued jobs, and waits in the terminal while it runs.
Progress uses standard error. The final JSON remains on standard output.
Read `CatalogueResult.json` for completed and blocked entries. Exit status 2 means coverage remains incomplete.
The catalogue also batches completed rescan inputs through the locally available vendor API.
Read its `native_verification` field and the separate application reports.
Missing API access prevents the whole catalogue from reporting completion.
Read `State/decoder-advice/<receipt>/Advice.json` for suggestions produced during the offline batch stage.
A suggestion requires an independently checked experiment before it can become a decoder rule.
Use `kit run --root . fusion --help` for all options.

To pause a run, open another terminal and use its existing output directory.
Let the active workers finish before you resume.

```sh
kit run --root . fusion --directory /tmp/KitFusion --pause
kit run --root . fusion --directory /tmp/KitFusion --resume
```

Resume from the same source revision. Kit reuses the original catalogue and worker settings.
To retry a parked native job after its owner restores the application, add `--native-ready` to `--resume`.

## Verify fractional circle authoring

Use the [circle regression cases](../../re/automation/CaptureTools/Catalogue/SolidWorks/Regressions/CircleCases.json) with `--authoring-cases` and `--author-samples`.
Select a fresh checkout pinned to the reviewed repair commit.
Choose an unused directory outside the checkout.
Pass the trusted SOLIDWORKS catalogue and host configuration.
Add `--prepare-only` to write the plan without launching an application.
The plan contains only the two selected cases and retains their edits, unit variant, principal-plane variants, and reopen checks.

When SOLIDWORKS is free, run the same command without `--prepare-only` into another unused directory.
An existing prepared-only directory cannot be resumed because it has no controller configuration.
Keep one desktop batch per machine under `Local\KitResearchControllerOracle`.
Preserve any existing SOLIDWORKS process and live capture directory.
Inspect the requested and created diameter diagnostics, strict dimension checks, saved-file measurements, and both healthy controls.
Process and compiler checks do not establish native geometry acceptance.
See [fractional circle driving](../Changes/Research/Workers/SolidWorks/Authoring/RecipeCircleDriving.md) for the defect and evidence limits.

## Read recipe availability

`AuthoringPlan.json` reports `authoring_mode_unselected` when a registered recipe belongs to another capture mode.
Its `available_capture_modes` list identifies those existing reservations.
`authoring_recipe_unavailable` remains the status for an entry without an executable route.
Explicit case filters retain `not_selected` for omitted entries.

The status does not authorize a mode change or start native work.
Qualification and holdout cases retain their execution guards.
These entries keep full catalogue coverage incomplete.
See [reserved recipe modes](../Changes/Research/Supervisor/Catalogue/Planning/ReservedRecipeModes.md) for the measured boundary.

## Keep the interfaces distinct

### Author new catalogue samples

New SOLIDWORKS runs keep an owned application session open across batches.
Document close and reopen checks release completed bundles to the separate decoder pool.
Set `verification_mode` to `fresh_process` in the private host configuration for independent-process evidence.
For optional CPU/RAM-admitted catalogue groups and overlapping fresh verification, see [catalogue desktop batching](../Changes/Research/Supervisor/Catalogue/CatalogueDesktopBatching.md).
A resumed desktop capture can reuse already verified groups from an earlier worker attempt. Keep `NativeCheckpoints` and the referenced `NativeAttempts` folders together. See [catalogue group checkpoints](../Changes/Research/Supervisor/Catalogue/Checkpoints/CatalogueGroupCheckpoints.md).

Fresh desktop catalogue batches qualify a repeated builder cohort's canary before admitting its other cases. Inspect the cohort circuit and retained phase lifetime when a canary fails. See [desktop trial failure prevention](../Changes/Research/Encoder/Desktop/DesktopTrialFailurePrevention.md).
See [continuous SOLIDWORKS capture](../Changes/Research/Supervisor/Catalogue/ContinuousSolidWorksSession.md) for lifecycle and evidence limits.
Startup and part opens retry up to three times.
Inspect the startup receipts, open-attempt log and separate [capture stage timings](../Changes/Research/Supervisor/Catalogue/SolidWorksOpenRetriesAndTiming.md) when a run is slow or cannot open.
Retries stop if cleanup cannot prove ownership or saved bytes change.

Add `--author-samples` to a catalogue run to create new native samples before
decoding them. `--authoring-cases` selects catalogue identities and validated
parameter overrides. `--prepare-only` writes the plan without launching CAD.
Discovery uses P01, P03, P04, and the five registered extrusion recipes.
Use `--capture-mode qualification` for P02. Use `--capture-mode holdout` for P05
and the four registered revolution recipes.

Add `--authoring-grid three-values` to vary each exposed parameter independently
across three legal values. Omit it to retain baseline cases. New SOLIDWORKS
recipes share one native authoring launch and one fresh verification launch
per batch of up to twelve cases, with separate decoder jobs. Existing saved
plans keep their recorded grouping. See
[larger SOLIDWORKS batches](../Changes/Research/Supervisor/Catalogue/LargeSolidWorksVerificationBatches.md).
Native execution requires a Windows desktop context outside AppContainer.
Native outputs persist under the run's `NativeAttempts` directory.
Routine shutdown records document closure and owned-process exit separately.
Proved forced cleanup selects bounded fresh-process recovery without accepting the forced exit as normal.
See [routine shutdown recovery](../Changes/Research/Workers/SolidWorks/Operations/RoutineShutdownRecovery.md).
New SOLIDWORKS authoring plans automatically share application startup across batches of up to three P01â€“P05 or written-recipe cases.
Each batch uses one authoring process and a separate fresh verification process.
Per-case decoder jobs start after native acceptance.
Saved plans retain their original job definitions.
See [paired-case batching](../Changes/Research/Supervisor/Catalogue/PairedCaseBatching.md) for limits and verification.
After both owned native phases finish, a case-level verification failure
records a `native_rejection` in the catalogue result. Verified sibling cases
can continue through their own decoder jobs.
[Batch rejection handling](../Changes/Research/Supervisor/Catalogue/SolidWorksBatchRejectionIsolation.md)
See [reusable recipe builders](../Changes/Research/Supervisor/Catalogue/ReusableRecipeBuilders.md)
for exact identities, limits, and evidence requirements.
The [thin-wall side check](../Changes/Research/Supervisor/Catalogue/SolidWorksThinWallSide.md)
covers the written thin-extrude recipe's native mode, bounds, and reopen.

SOLIDWORKS needs `--solidworks-host` with installed executable and interop paths.
Fusion needs its native worker options and `--fusion-lifecycle` for automatic
owned restart. Use the same source revision across workers and the selected
checkout. Pause/resume keeps the existing native and decoder receipts.

If the SOLIDWORKS launcher reports an unobserved normal exit, inspect the
native and owner receipts under `NativeAttempts`. Retain the run directory and
use a fresh directory to verify a changed worker on the same case parameters.
See [catalogue capture shutdown](../Changes/Research/Supervisor/Catalogue/SolidWorksCaptureShutdown.md).

See [catalogue sample authoring](../Changes/Research/Supervisor/Catalogue/CatalogueSampleAuthoring.md)
for the case format, native host requirements, limitations, and evidence rules.

| Command                                       | Contract                                                   |
| --------------------------------------------- | ---------------------------------------------------------- |
| `kit convert SOURCE DESTINATION`              | User conversion through the SDK and its output policy      |
| `kit decode SOURCE`                           | Working-file inspection with a `kit.decode` report         |
| `kit research --root CHECKOUT solidworks ...` | Pinned input, unchanged neutral document, separate receipt |
| `kit research --root CHECKOUT fusion ...`     | Pinned batch, per-asset receipts, run summary              |
| `kit research --root CHECKOUT supervisor ...` | Existing configured runner sessions and controller state   |

The research checkout can differ from the installed CLI checkout.
The selected script starts in a fresh interpreter and explicitly loads its own SDK source.
The CLI forwards reader output and exit codes without reconstructing fingerprints or receipts.
It executes no shell and imports no research modules into production conversion.
The packaged `KitCli` developer composition lives in `Cli/`, separately from the two SDK packages in `src/`.
Conversion and inspection do not import its process launcher dependencies.

## Replay retained SOLIDWORKS catalogue archives

Use this offline procedure when the reader changes after native authoring and verification.
Keep `CatalogueResult.json` and the content-addressed `Store` from the authored catalogue output.
For a programme, use the result under its `Catalogue` directory.
Obtain the result's SHA-256 from the expected catalogue receipt.
Select a new output directory outside the original catalogue directory.

```sh
kit research --root CHECKOUT catalogue-replay \
  --catalogue-result OLD/CatalogueResult.json \
  --catalogue-sha256 RESULT_SHA256 --output NEW_REPLAY --workers 2
```

This command reuses independently verified archives and their original native observations.
Add `--sample solidworks:SAMPLE_ID` to replay a specific recorded sample.
Repeat `--sample` to replay multiple samples.

Read `Replay.json` for summary counts and `Decoder.json` for the decoder identity and options.
The summary links to case reports with current and previous findings.
Each research evidence file contains the exact neutral JSON in its `document_json` field.
Exit code `2` means the output records unresolved or unsupported archives.
Exit code `1` means an input or replay error prevented publication.
Check the recorded report digest and restore missing or changed store objects before retrying.
Use a fresh native run for changed writer bytes or when there are no corresponding native observations.

See the [offline replay change](../Changes/Research/Readers/Catalogue/CatalogueOfflineReplay.md).

## Request Codex repairs for saved SOLIDWORKS cases

### Keep native capture ahead of repairs

Add `--capture-priority` to overlap independently ready native catalogue chunks with repairs from sealed snapshots.
This mode also removes the historical saved-catalogue startup gate.
It preserves the configured cumulative provider allowance and leaves proposed changes unapplied.

```sh
kit run --root CHECKOUT solidworks --capture-priority --directory NEW_RUN --codex-repair PROFILE.json
```

For an existing run, pause its controller and wait for native work to drain.
Keep its original source checkout unchanged.
Use a newer trusted controller checkout explicitly:

```sh
kit run --root CONTROLLER solidworks --capture-priority --native-root ORIGINAL_CHECKOUT --directory EXISTING_RUN --resume
```

Inspect `CapturePriorityController.json`, `CapturePriorityResult.json` and `RepairQueue/Status.json`.
Use `--repair-source OLD/CatalogueResult.json` to queue a retained catalogue alongside capture.
Use `--repair-state EXISTING_REPAIR_DIRECTORY` to retain its proposals and cumulative call reservations.
Stop the previous repair owner before sharing its state.
Keep the source report beside its original `Store`.
Missing provider access or an exhausted model allowance stops repair dispatch while independent native work can continue.
Native controls, application ownership, memory admission and finite recipe coverage remain required.
The runner does not select work from the live GitHub Project or import historical native captures automatically.
See [behavior and verification](../Changes/Research/Supervisor/Catalogue/Scheduling/CapturePriorityScheduling.md).

### Use serial repairs

New native catalogue programmes select capture priority by default. To use the serial repair path without native authoring, start an offline programme with `--offline`; `--repair-saved` also uses the separate offline saved-result path. Existing programmes retain their saved mode on resume. See the [serial repair routing gotcha](../Gotchas/Research/Supervisor/Investigator/SerialRepairDefault.md).

Enable the optional repair step when running the SOLIDWORKS catalogue research programme.
Use a trusted checkout, an authenticated Codex CLI and a Linux Docker engine. Use an immutable local qualification image ID or set `image` to `auto`. Automatic preparation uses uv, the checkout's locked Linux wheels and the digest-pinned base image on the first eligible gap. Package downloads need network access. The candidate itself runs offline. See [qualification image requirements](../Gotchas/Ci/Dependencies/CodecQualificationRuntime.md).

Create a JSON profile with four required fields.
Use `image` for the immutable image ID and `modules` for the tracked SOLIDWORKS adapter files Codex can change.
Use `guidance` for approved format evidence and `max_calls` for the permitted number of Codex requests.
Include only guidance and source modules that you can send to the provider.
To give Codex the expected and actual measurements for the saved failures, add `"share_failure_evidence": true`. The request receives up to eight distinct examples per gap with units, comparison scope, status and tolerance where available. Archive names, design names, raw bytes and local paths stay on the host. Existing profiles keep measurements local.
To reuse the profile for new catalogue runs, set the SOLIDWORKS preset option
`--codex-repair` to its absolute path. The programme saves the profile with its run plan.

For unattended native runs, save the profile once as `~/.kit/desktop/SolidWorksRepair.json`. A scheduler can instead set `KIT_SOLIDWORKS_REPAIR_PROFILE` to its absolute path. An explicit `--codex-repair` overrides both. An unconfigured host retains the existing catalogue behavior.

To pick up a parked run before allocating another native batch, add `"saved_catalogue": "/absolute/path/to/Catalogue/CatalogueResult.json"` to the standing profile. Keep the report beside its original `Store`. The normal `kit run solidworks` command pins the report at startup and processes the saved cases first. Runs under the same output parent share the saved report's repair evidence and cumulative budget for an identical revision and profile. Each programme has its own `CodexRepair/Result.json` pointing to the shared evidence. A plain `--resume` uses that programme's saved authorization. To increase a parked programme's budget, pass the explicit four-field profile with the increased limit and `--resume`.

Choose a new output directory outside the research checkout.
Start a catalogue programme with the profile.

```sh
kit run --root CHECKOUT solidworks --offline --directory NEW_RUN --codex-repair PROFILE.json
```

For retained cases, keep `CatalogueResult.json` alongside its original `Store` directory.
Choose an unused output path outside the original catalogue directory and research checkout.
Run the same repair step without starting SOLIDWORKS.

```sh
kit run --root CHECKOUT solidworks --codex-repair PROFILE.json \
  --repair-saved OLD/Catalogue/CatalogueResult.json --directory NEW_REPAIR
```

Review the group records, proposed patches, and saved-file replay results.
The `failure_report` path in the result points to a JSON Lines file with one observation per saved file and field. Each row includes the case, archive, source digest, JSON pointer, reason, expected result and actual reader output. A measured expectation identifies its bound native evidence. A structural criterion and an unmeasured value have separate labels. The blocked programme result includes the first observation.

Each `Request.json` records the finding actually sent and the model choice. Routine groups use Terra with low reasoning. A whole-reader refusal or distinct measured fields failing within the same saved file use Sol with medium reasoning. Repeated examples of one field share a request. Candidate replay records before and after at the original pointer in `Offline-*.json`, together with the control outcome. The programme waits for replay before starting another native chunk.
For a programme, find these under `CodexRepair` in the output directory.
For a retained run, find these in the selected output directory.
Use the replay result to decide whether to pursue a candidate or collect an independent measurement.
Keep the original catalogue result and the proposal records for investigation.

Resume a programme with its existing directory and `--resume`.
For a retained run, repeat its command with the same profile, result and output directory, and add `--resume`.
The repair step reuses recorded proposals. Two workers can propose and test independent groups concurrently. Request reservations share the original cumulative budget. Grouping and replay reuse the same baseline cache. Each proposal uses one isolated container with a fresh reader process for each file. Controls and representative affected files run first. A refutation stops further files and records incomplete coverage.
A failed request, an interrupted request without a response, or an exhausted call budget blocks further native batches.
To extend the cumulative call budget, increase only `max_calls` and supply the profile again with `--resume`.
An increased budget also permits a fresh attempt for a group with a recorded provider failure. A reservation with no recorded response stays blocked to prevent a duplicate charge.
When the Docker runtime or pinned image is unavailable, the repair report records the blocker before any provider request.
A recorded refutation or a request for more evidence allows unrelated pending batches to continue.
The programme remains blocked when all queued work finishes and coverage remains unresolved.

Apply a candidate only through the normal codec review and qualification workflow.
This procedure applies to captured catalogue cases.
The source-depth desktop benchmark uses its own execution path.

See the [grouped repair change](../Changes/Research/Readers/Catalogue/CatalogueCodexGapReplay.md).

## If the command fails

| Symptom                              | Action and stop condition                                                                      |
| ------------------------------------ | ---------------------------------------------------------------------------------------------- |
| Missing research script              | Select the intended trusted PR #94 checkout                                                    |
| Missing pinned Git object            | Fetch the manifest's committed revision before retrying                                        |
| Hash or prefix mismatch              | Restore or review the intended pin; do not relax checks                                        |
| Existing output directory            | Choose an unused path; no overwrite bypass is exposed                                          |
| Fusion requires Python 3.14          | Install or run the CLI with that interpreter                                                   |
| Windows supervisor checkout rejected | Use a trusted checkout with Windows CLI shutdown protocol 1 and the Windows dependencies above |
| Runner unavailable                   | Configure an implemented runner or retain the blocked prerequisite                             |

Tests execute only in remote CI.
The Linux and Windows [compatibility jobs](../Changes/Commands/ResearchCandidateCompatibility.md) install the CLI from the workflow candidate and select a separate research checkout at the same revision.
See [the change record](../Changes/Research/DeterministicResearchCli.md) for compatibility coverage and limits.

## Start research from a CAD file

```sh
kit run --root . fusion --input part.f3d --directory /tmp/KitPartRun --advisor codex
```

Use `solidworks` for a part or assembly from SOLIDWORKS. The runner snapshots up to 128 MiB of input, inventories its streams, attempts a strict neutral decode, and uses the partial reader if strict decoding refuses the file.

The run saves the successful decode layers and a `FileScope.json` report containing the input digest, reader refusals, features without mapped experiments and stream intervals without cited provenance. Intervals are zero-based and end-exclusive within each uncompressed stream. A cited range can still contain unresolved fields.

Read `feature_layer` for the neutral document used to select experiments.
Read `provenance_layer` for the document used to cite stream intervals.
If a strict Fusion read supplies no usable spans for known members, the runner requests partial provenance from the same input.
The runner checks the source digest and member bounds before it uses those spans.
The strict document still drives feature selection, and the runner retains both successful reports.
See the [file scope change entry](../Changes/Research/Encoder/FileScopeAttribution.md) for the observed coverage and limits.

Typed blind-boss and through-all cut records select the existing P03 and P04 research experiments. The experiments use their controlled corpus. Their receipts can inform the investigation of the input. File-driven runs report incomplete coverage until independent evidence establishes whole-file semantics.

If strict Fusion decoding stops at an unknown class, the run locates the exact segment and object in the native report, checks its class GUID, and follows typed local and cross-segment references until no new reachable objects remain. `Input-references.json` records each field and its target, including missing targets. Cycles and repeated references preserve their edges.

For a Fusion variant present in a measured paired capture, the run also decodes both baseline saves. It verifies their digests and compares aligned numeric and Boolean fields by segment, object, class and field. `Input-repeat-save.json` identifies repeat-stable fields that differ in the input. Their functional interpretation still requires distinguishing controls.

When a design graph class identity is missing, the runner checks the saved segment version and base class against its decoded wire schema, runtime reflection and recorded class vocabulary. On agreement it adds one binding in a temporary copy of the reader, reruns strict decoding and examines the next refusal. It tries at most 32 bindings. A progressing run writes `DesignNames.patch` and `Input-design-names.json`. Review the source revision and evidence before applying the patch with `git apply --check --index DesignNames.patch`.

For models outside the single-extrusion projection, `Input-timeline.json` follows each component's saved feature order. Where measured evidence is available, it compares the recovered fields to an independent capture. Paired captures can also yield `Input-body-measurements.json`. A unique single body can be measured even when its decoded display name disagrees. Other Fusion studies are looked up by the input digest in tracked ground-truth records. The report identifies whether a measurement came from a reopen or from the live feature before export.

For Fusion inputs, inspect `Input-body-correspondence.json` to identify individual bodies. When a tracked vendor capture matches the input's digest and size, the runner compares volume, surface area and centroid. It reports display names only when every body has exactly one independent match and those matches cover every captured body once. Each match includes the native user name, creation index and position in the saved body collection.

The correspondence report evaluates two predictions for each measured, unnamed body: the English prefix `Body` followed by its creation index or by its one-based position in the saved collection. It records counterexamples for each prediction. When both fit, it selects `RemoveFirstDefaultBody`. On a configured Fusion oracle, run `node re/Fusion/LocalOracle/RunLocked.mjs re/Fusion/LocalOracle/FeatureAuthoring/CaptureDefaultNames.py` to create that control. It removes the first of two independently extruded bodies and records the survivor's displayed name and geometry before export. Once the capture and export are tracked, run the decoder on the export to compare both predictions.

When the Fusion native model parses but its state encoder rejects a journal record, the runner examines the types produced by the installed reader. For missing frozen journal records with field-only declarations, it stages an explicit registry change, verifies native model equality after a complete semantic-state encode/decode cycle, then replays the native CLI in a fresh process. A successful run writes `BrepTypes.patch` and `Input-state-repair.json` and uses the recovered native report in the same investigation. Apply the patch only against its recorded base. This check establishes state serialization on the input file.

Body correspondence keeps historical body records in the inventory. A body missing from its recorded parent's complete, unambiguous collection is excluded from the current-body comparison only when no other decoded collection lists it.

Older captures sometimes omit centroid. When both inventories have exactly one current body, the runner can compare volume and area alone. Each accepted correspondence records the measurements it used. Multiple bodies still require all three centroid coordinates.

Every successfully parsed Fusion native model is eligible for timeline recovery. The report uses typed graph links to recover construction-plane and sketch names, and checks ordered names against a digest-matched captured timeline when available. A graph refusal is recorded in FileScope.json so the remaining analyses can finish.

The timeline report also follows each component's parameter table. For double parameters it checks the reciprocal binding, saved numeric value and owning timeline feature, and reports the name, expression, native value, display unit and role. Unsupported members retain a refusal. Captured parameter measurements are compared by unique name across the inventory.

For a named feature whose decoded label disagrees with a pinned vendor timeline, the runner searches its direct typed references for the measured user name. A unique field and target class must explain the mismatches for that feature class. A fresh reader process replays the proposed registry, checks every affected label and preserves other labels and feature order. A successful replay writes TimelineNames.patch. The patch contains field and class names only.

When a single feature owns the saved numeric parameters and the vendor inventory count differs, the runner can use up to eight other digest-pinned exports to infer which saved parameter roles appear in the vendor inventory. It uses the native feature family to locate controls and compares typed references, scalar modes and role sets. At least two matching controls must agree. The input export is held out, and its measured fields are used only to check the prediction. The timeline report preserves all stored parameters.

Parameter projection also uses fully exported study captures that measured the model parameter collection at the end of the timeline. The runner verifies the file digest, size, feature identity, parameter getter status and native context. If the input has no measurements, a prediction is reported separately from a held-out match.

On a SOLIDWORKS part with a decoded document and container, Input-dimension-evidence.json searches numeric encodings and displacements after a tagged dimension name in resolved feature streams. The runner trains on measured edits from other recipes and checks the input's named dimensions against actual stream bytes, neutral-reader spans and available vendor edit measurements. Missing or repeated names remain unresolved.

The dimension scan covers numbered configuration streams and their resolved-feature streams. After training, it scans the input directly for framed named dimension records, even when neutral projection fails. Each candidate retains its name, stream, byte offset and raw system value. Comparing named owners and spans requires a neutral document. The [degree symbol classifier](../Changes/Solidworks/Archive/DegreeSymbolClassification.md) preserves angular declarations before owner and measured-value comparison.

The SOLIDWORKS dimension report includes saved equations from numbered configuration streams. For a sum or difference of two named dimensions divided by a positive integer, it replays the expression using the recovered native values. Across sibling edit-and-restore measurements it tests both signs and divisors 1 through 16. The strongest result requires independent changes to each operand, a unique surviving operation, and agreement with a held-out export's vendor measurements and equation text.

Equation replay requires the configuration's relation-manager count to agree with the recovered list and the six-byte relation trailer to match. Numeric global literals include their explicit unit when present. These checks establish saved record framing, not vendor regeneration.

The file-driven run selects the existing P01 paired experiment when a sketch contains a single closed axis-aligned rectangular profile and at least two linked driving length constraints. FileScope.json records the sketch and driving parameter IDs used for dispatch.

For single-configuration SOLIDWORKS parts, the dimension report compares the keyword XML's feature IDs, dimension names and display values with the configuration's discovered binary records. Length comparisons use the file's recorded display precision. A match must identify one record which is also unique to that XML dimension. Other matches retain their ambiguity. This corroborates two representations inside one file.

For ambiguous keyword matches, the runner tests whether a dimension follows its owner's binary feature-name marker. It checks unambiguous dimensions first, groups the results by native feature kind, and excludes the target owner from supporting examples. A competing location stays ambiguous unless a single compatible marker interval survives. The proposed location remains a research hypothesis.

In SOLIDWORKS dimension evidence, inspect `keyword_evidence.dimensions[].integer_encoding_hypotheses` for alternative interpretations of unmatched displayed integers. Each entry records the stream, byte offset, and matching integer formats. These candidates do not count toward verified coverage.

For explicit SOLIDWORKS sketch pattern count classes, inspect `keyword_evidence.pattern_counts`. The decoder reads a named parameter and its linear or circular handle in the same saved feature interval, then compares their common count with the keyword dimension. The report includes both offsets and all compatible integer widths.

The [sketch count integration checks](../Changes/Research/Inference/Validation/SketchCountReviewCoverage.md) cover unitless export and exclude count-based distance constraints.

The pattern count reader searches the first 1,024 bytes of typed count handles in other saved parts for nine numeric encodings. Inspect `pattern_count_rule` for the intersection of matching offsets and encodings, the training file and stream hashes, and the held-out hashes. The decoder uses the surviving rule only when controls from multiple documents vary the count and cover both linear and circular patterns.

A strict SOLIDWORKS run can emit `SketchPatternCounts.patch` when it discovers a supported pattern family missing from the public reader registry. The command stages the candidate in temporary source, runs the public decode command, and checks the held-out count, integer type, empty unit, native span and every unrelated parameter. The accompanying `Input-pattern-count-reader.json` identifies the base commit and parameter IDs.

`keyword_evidence.feature_pattern_evidence` contains the training and held-out results for linear and circular feature pattern instance counts. A dimension with `pattern_count_reader_mismatch` has a decoded native count that still needs a corresponding public reader correction. A `verified_pattern_count` also agrees with the public parameter's unitless integer and exact scalar span.

For repeated SOLIDWORKS dimensions, inspect `keyword_evidence.extrusion_depth_evidence` for the training models, mirror locations and held-out predictions. Rows marked `paired_radial_dimension` identify the driving scalar, the separate display copy and the circle referenced by the neutral constraint.

For unresolved SOLIDWORKS features, inspect `discovered_feature_fields` in `Input-dimension-evidence.json`. The decoder searches for mirrored scalar fields for the input's own feature types and dimensions. A successful strict reader replay can produce `MirroredFields.patch` and `Input-mirrored-field-reader.json`.

For repeated SOLIDWORKS diameters, inspect the owning sketch, scalar offset, and measured center and rim in [sketch dimension evidence](../Changes/Research/Inference/SolidWorksProfileDimensionEvidence.md). Rounded angles can also report a verified mirror with its exact reader offset.

For dimensions with repeated values across different features, [owner anchors](../Changes/Research/Inference/SolidWorksOwnerAnchors.md) record the independently observed relationship used to select a source span.

When a SOLIDWORKS run generates multiple reader changes, apply the cumulative `Reader.patch` to its recorded base. The [successive reader passes](../Changes/Research/Inference/SuccessiveReaderPasses.md) report shows which parameters each pass verified.

A `paired_sketch_length` result records the driving and display offsets for a [full-precision sketch length](../Changes/Research/Inference/PairedSketchLengthPrecision.md).

For a `verified_native_radius` result, the [referenced circle dimension](../Changes/Research/Inference/ReferencedCircleDimension.md) entry explains how to inspect the saved center and rim.

The [revolution angle ownership](../Changes/Research/Inference/RevolutionAngleOwnership.md) report includes the axis ID, angle span, end specification and copy offsets for each verified revolution.

Use [local control parts](../Changes/Research/Inference/LocalControlParts.md) to supply a saved part with `--control`. Field-discovery passes use [registered discovery controls](../Changes/Research/Inference/DiscoveryControlEligibility.md). The dimension report records each supplied hash and its eligibility.

The [single-dimension control experiment](../Changes/Research/Inference/SingleDimensionControlExperiments.md) compares matching saves automatically. Inspect `next_control_edits` for the exact parameter and proposed native value when a distinguishing control is missing.

For standalone spheres and tori, see [analytic solid reader generation](../Changes/Research/Inference/AnalyticSolidReaderGeneration.md) for the generated script, its required Python paths and the native comparisons that gate the patch.

For standalone planar shells and geometry journals, [planar journal replay](../Changes/Research/Inference/PlanarJournalReplay.md) describes state reconstruction and comparison with a measured snapshot.

For an extracted native configuration stream, use [raw scalar reader inference](../Changes/Research/Inference/RawScalarReaderInference.md) to fit a numeric layout to discovery measurements and replay it on another raw stream with `--control`.

Use [scalar feature associations](../Changes/Research/Inference/ScalarFeatureAssociations.md) to distinguish measured feature names from candidates that depend on the preceding serialized marker.

Use a single-parameter edit to [compare generated scalar readings across two native parts](../Changes/Research/Inference/PairedScalarChanges.md).

For known native captures, the single-input command [selects measured controls automatically](../Changes/Research/Inference/AutomaticScalarControls.md).

For an unrecognized ZIP package, inspect [member structure and cross-file references](../Changes/Research/Inference/UnknownArchiveMembers.md).

[Native FreeCAD input](../Changes/Research/Inference/FreeCad/FreeCadFileResearch.md) also runs the neutral feature reader and compares matching recorded controls.

See [edited native extrusion depths](../Changes/Research/Inference/FreeCad/FreeCadDepthEdits.md) when the embedded model is stale.

[Edited prism evidence](../Changes/Research/Inference/FreeCad/EditedPrismEvidence.md) compares the predicted solid with its saved shape member.

[Edited extrusion graph recovery](../Changes/Research/Inference/FreeCad/EditedExtrusionGraph.md) records the candidate feature definition and its driving parameter.

The generated reader and graph receipt retain the same input identity in `source_sha256`; see [queue reader repairs](../Changes/Research/Inference/Validation/QueueReaderRuntimeRepairs.md).

[Derived extrusion readers](../Changes/Research/Inference/FreeCad/DerivedDepthGraphReader.md) capture replayed native-to-graph bindings in Reader.patch.

[Complementary depth discovery](../Changes/Research/Inference/FreeCad/ComplementaryDepthBindings.md) explains the extra controlled variations and independent replays.

[SolidWorks scalar display precision](../Changes/Research/Inference/SolidWorksScalarPrecision.md) covers rounded declarations and diameter and radius dimensions.

[Native scalar record roles](../Changes/Research/Inference/ScalarRecordRoles.md) distinguish driving records, display values and unclassified trailers.

[Pattern count encoding evidence](../Changes/Research/Inference/NamedPatternCountEvidence.md) records competing interpretations at named scalar offsets.

[Counted text discovery](../Changes/Research/Inference/CountedTextDiscovery.md) generates a prefix reader for related raw streams.

[Resuming text decoding after a gap](../Changes/Research/Inference/ManifestTextGaps.md) describes the bounded search and held-out replay.

[Executable text-gap experiments](../Changes/Research/Inference/AdvisorTextExperiment.md) explain how an advisor choice advances a stalled raw stream.

Catalogue finalization verifies completed scope inputs after the supervisor settles, even when later scopes still await evidence.
Paused runs do not start a native batch.
Later scopes remain dependent on every predecessor job; a memory reserve can therefore leave the first scope queued and later scopes waiting for evidence.
See [native verification queue repairs](../Changes/Research/Automation/NativeVerificationQueueRepairs.md) for file-boundary behavior and verification evidence.

## Replay clustered catalogue failures

Use the existing research controller store to inspect unresolved groups with `failure-status`.
After a decoder or comparison change, use `failure-replay --cluster CLUSTER_SHA256` to schedule affected retained bundles.
Run the existing supervisor to execute those reader jobs.
Unchanged requests deduplicate, and replay does not request another native capture.

The original canonical capture, source pins and saved-file evidence must remain available and unchanged.
Partial neutral exports remain research envelopes with unresolved qualification flags.
No model repair provider is configured.
See [cache usage and verified limits](../Changes/Research/Supervisor/Catalogue/Recovery/CatalogueFailureCache.md) for commands, layout requirements and process evidence.
## Investigate decoder deadlines

Separate input preparation, source pinning, public reader execution, cache persistence and result publication when profiling a deadline stop.
Record wall time, CPU time, input hashes and the exact source revision for each stage.
A small working set does not establish that the reader used the execution budget.
Use copied sealed captures and a separate output directory; keep active stores and settled receipts unchanged.
On Windows, repeated verified artifact intake avoids synchronizing disposable duplicate data, while new artifacts retain normal durability.
The [artifact reuse change](../Changes/Research/Controller/VerifiedArtifactReuse.md) records measured boundaries and the remaining historical-attribution limit.
Do not resize a deadline from an input-size or memory correlation alone.

## Related information

- [Queue Fusion diagnostic repairs](../Changes/Research/Inference/Validation/QueueFusionDiagnosticRepairs.md)
- [Fusion vocabulary refusal stages](../Gotchas/Research/Readers/FusionVocabularyRefusalStage.md)
- [General CLI](CommandLine.md)
- [Research plan](../Reference/Research/AutomationPlan.md)
- [Step register](../Reference/Research/AutomationSteps.md)
- [SOLIDWORKS reader](../Reference/Research/SolidworksResearchReader.md)
- [Fusion reader](../Reference/Research/FusionResearchReader.md)

## Export a qualified codec change

Supply a reviewed format rule, a completed scope and at least two tracked files with independently measured semantic values. Pin the checkout to the request's full Git revision. Use a trusted local Docker image with Python 3.14 and any dependencies the selected adapter requires. Pass its immutable image ID (from `docker image inspect --format '{{.Id}}' IMAGE`).

The hosted promotion gate [builds its image with frozen, hash-verified SDK runtime requirements](../Changes/Ci/Testing/CodecRuntimeDependencies.md) before qualification. Dependencies installed on the host are unavailable inside a bare image. Probes retain network isolation and separate read-only candidate and reference sources.

```sh
kit run --root . fusion --catalogue Catalog.sqlite --directory Run \
  --codec-request request.json --codec-image "$IMAGE_ID" --codec-output reader.patch
```

To use a settled run, take the assessment job ID and receipt digest from the scope's jobs in `Run/CatalogueResult.json`.

```sh
kit research --root . codec-patch --store Run/Store --job "$JOB" --receipt "$RECEIPT" \
  --request request.json --image "$IMAGE_ID" --output reader.patch
git apply --check --index reader.patch
git apply --index reader.patch
```

A request contains these fields.

| Field                                     | Required value                                                                                                                                                |
| ----------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| `name`, `base`, `scope`                   | PascalCase patch name of 4â€“19 letters, full Git commit and exact scheduled scope                                                                            |
| `reference`, `rule`                       | Tracked research Markdown path under `re/` and a written interpretation of the corroborated finding                                                           |
| `modules`                                 | Explicit Python source paths under `src/convert/adapters/` or `src/convert/Formats/`                                                                          |
| `contract.mode`, `contract.target_suffix` | `reader` with an empty suffix, or `writer` with the output extension                                                                                          |
| `contract.cases`                          | Two to sixteen objects with tracked `file`, its `sha256`, and an `expect` mapping from decoded document JSON pointers to independently measured scalar values |

For example, an expected value for the first circle sketch entity can be expressed as `{"/document/sketches/$tuple/0/entities/$tuple/0/geometry/$type":"CircleGeometry"}`. Each case must also check a feature-history value and a parameter value. For a writer, measure the same field on at least two controls with different expected values so a constant output cannot pass both. Select measurements specific to the proposed change. The exporter runs the repository recorded-payload scanner before qualifying a candidate.

When the baseline fails a measurement, Codex receives the selected modules, the reviewed rule and the finding. The default is GPT-6.2-Sol at medium reasoning effort. Keep proprietary contents out of the written rule. Supply `--candidate replacements.json` (or `--codec-candidate` during a catalogue run) to qualify a mapping from each selected path to its complete proposed source without a model call.

Qualification runs each case through the public CLI in a network-isolated container. Writer cases reopen the generated file with the reader from the pinned base. The resulting Git patch includes codec changes, a replayable regression, the pinned cases and a change entry. Review the patch for generalization and donor data. Native application reopen, editing and losslessness still require the format's acceptance controls.

## Recorded native feature ladders

The [2026 feature ladder package](../../re/FeatureLadders2026/README.md) retains native inputs, strict outcomes, and typed-native inspection reports.
Its manifest includes failed and blocked cases. These research outcomes do not qualify conversion or complete semantic recovery.

## Verify the selected launcher

Another installation can shadow the executable installed with Python 3.14.
Resolve `kit` before resuming a durable native campaign and inspect its entry-point interpreter.
Use the verified installation's absolute path if necessary.
The [shadowed launcher gotcha](../Gotchas/Research/Supervisor/Runtime/ShadowedKitLauncher.md) records the observed supervisor failure and safe repair.

## Circular rim fillet qualification pack

The [rim-fillet pack](../../re/Fusion/RimFilletPack/README.md) separates source-free writer acceptance, typed reconstruction and public conversion refusals.
Replay uses existing codecs without a CAD runtime. Native measurements remain revision-bound research evidence.

Conversion refusal checks must follow the first applicable strict reader or writer boundary. A reader improvement can expose an existing feature-history, material or manager-context refusal without admitting conversion. Preserve exact diagnostics, input bytes and destination controls; see [native refusal compatibility](../Changes/Ci/Testing/Refusals/NativeRefusalCompatibility.md).

## Bounded fillet recipe qualification

The research `fillet-constant` builder is reserved for qualification mode.
Its [validation contract](../Changes/Research/Catalogue/FilletValidationContracts.md) requires an object parameter map and exact finite seed and radius identity.
Select it through an explicit `--authoring-cases` file with
`--capture-mode qualification --authoring-grid baseline`. It accepts only the
bounded circular symmetric XY block-edge contract; unsupported orientations,
radii and curvature-continuous profile fail before native scheduling.
See [the scoped contract](../../re/automation/Acceptance/CatalogueFillet/README.md)
for the measured composed-source desktop scope and remaining limits. Compiler success does not admit
this family into discovery or establish conversion acceptance.

## Bounded chamfer recipe qualification

The research `chamfer-angle-distance` builder stays qualification-only. An explicit
case supplies `distance_mm`; angle remains the written 45 degrees. Unknown angles,
orientations, modes and selectors are refused before native dispatch.
[The scoped contract](../../re/automation/Acceptance/CatalogueChamfer/README.md)
retains provisional domain limits and pending native readback. A compiler pass
does not establish native or portable CAD acceptance.

## Bounded simple-hole qualification

Select family:holes:simple-hole through an explicit authoring case with diameter_mm, --capture-mode qualification and --authoring-grid baseline. Blind flat-bottom and through-all programs have independent typed end-condition contracts; the 118-degree drill-point variation remains unsupported. [The scoped evidence](../../re/automation/Acceptance/CatalogueSimpleHole/README.md) retains process verification and pending native placement/readback. This does not admit discovery or establish portable CAD acceptance.

## Qualification-only inward shell

The bounded shell builder uses feature `family:prismatic:shell`, `thickness_mm`, `--capture-mode qualification` and `--authoring-grid baseline`. Pass the selected checkout's `re/automation/Acceptance/CatalogueInwardShell/Cases.json` through `--authoring-cases` to the existing `kit run --root CHECKOUT solidworks` programme, with an unused output directory and exclusively owned configured native host. The generated top face is removed inward; outward and alternate-thickness requests remain unsupported. The .5/1/1.75/3 mm cases remain research qualification inputs, without discovery or portable acceptance. [Contract and measured process evidence](../Changes/Research/Catalogue/InwardShellAuthoring.md) distinguishes compiler/planner proof from the pending native creation/edit/fresh-reopen boundary.

## Combined catalogue builder delivery

The [catalogue builder integration](../Changes/Research/Builders/CatalogueBuilderIntegration.md) combines the bounded chamfer, hole, shell, move, scale, draft and mirror research builders.
Use the existing qualification mode, written recipe names and explicit case files.
Existing unsupported-mode refusals remain required.
Historical native evidence stays bound to its original source; the combined delivery does not establish portable or product CAD acceptance.

Staggered catalogue groups use [bounded ready-phase coordination](../Changes/Research/Supervisor/Catalogue/Scheduling/CatalogueReadyPhaseCoordination.md) to offer a finished author's fresh verifier an admission opportunity. Resource limits remain authoritative; inspect its separate phase scheduling events beside the native utilization timeline.

For explicitly authorized memory experiments only, a desktop host may set `"desktop_learned_commit_margin": 1.10`. This changes mature same-bucket commit estimates, adds held-process allocation limits and owned pressure cleanup, and falls back conservatively for an affected group. The [experiment entry](../Changes/Research/Supervisor/Catalogue/Scheduling/CatalogueLearnedCommitExperiment.md) describes the exact unchanged reserves, sampling prerequisite, receipts and descendant-containment limits. Omit the option for the conservative default.

## Wait for an occupied desktop oracle

For desktop SOLIDWORKS catalogue runs, the host JSON can set `desktop_oracle_wait_seconds` to an integer from zero to 1800. Omission or zero preserves immediate refusal. Waiting requires `desktop_workers` and fresh-process verification. Pause and deadline cancellation preserve controller records; resume a cancelled run with its existing command and `--native-ready` after the oracle owner releases the application. See [oracle admission behavior and evidence limits](../Changes/Research/Supervisor/Catalogue/Admission/CatalogueOracleWait.md).

For `fresh_process` verification with `desktop_workers`, set `desktop_standby` to an integer from zero to four. Zero is the default and starts every process on demand. A positive value requests that many unused processes within the existing worker, startup, memory and commit limits. With one worker, the pool can refill after the phase process exits. Review standby events in `PhaseScheduling.jsonl` and the assignment fields in each phase's `Lifetime.json`. The verifier opens unique copies in the phase session directory and preserves the original archive hashes in its receipts. [Standby behavior and evidence](../Changes/Research/Supervisor/Catalogue/Scheduling/SolidWorksDesktopStandby.md)
### Group retained catalogue decode findings

From the checkout, run the offline report against one or more existing authoring runs:

```sh
python -B re/automation/CatalogueDecodeFindings.py --since 2026-12-14T00:00:00Z RUN_A RUN_B > Findings.json
```

Choose an output path outside the runs. Use `--until` with an exclusive timestamp to fix a comparison window. The report groups recurring reader findings by application, feature, exact path and reason. Each group links back to a checked receipt and result at each observed decoder revision. Use the exemplars to select cases for deterministic repair and held-out verification. See [retained decode findings](../Changes/Research/Automation/CatalogueDecodeFindings.md) for what the report measures and what evidence is still required.

### Inspect catalogue native retries

Read failed phase `Lifetime.json` together with each `DesktopGroup*.Recovery.json` before interpreting resource summaries.
The [catalogue retry repair](../Changes/Research/Supervisor/Catalogue/Scheduling/CatalogueRetryBackoff.md) records cooldown decisions and separates author and reopen failure counters.
A completed retry does not remove the failed attempt or qualify unresolved decoding.

Parallel native workers share `open-attempts.jsonl` within their capture.
The [serialized telemetry writer](../Changes/Research/Supervisor/Catalogue/Scheduling/CatalogueOpenAttemptTelemetry.md) retains complete records and rejects unresolved file failures.
Keep failed logs and their checkpoint receipts. Never edit a log to qualify a capture.

Staggered catalogue groups use [bounded ready-phase coordination](../Changes/Research/Supervisor/Catalogue/StackUnion/CatalogueReadyPhaseCoordination.md) to offer a finished author's fresh verifier an admission opportunity. Resource limits remain authoritative; inspect its separate phase scheduling events beside the native utilization timeline.

## Correct failed reader and writer runs

Pass `--codec-repair-plan` to the round-trip command, or configure `~/.kit/desktop/ReaderWriterRepair.json`.
The plan authorizes reader and writer modules through existing independent promotion contracts.
See [reader and writer failure correction](../Changes/Research/Encoder/Correction/ReaderWriterFailureCorrection.md) for its fields and acceptance limits.
A qualified offline patch requires native acceptance and PR review before deployment.

For an authorized isolated native trial, add the change record's `deployment` object to the correction plan.
Set `native_ready` only after coordinating the exclusive native oracle.
Use `ActiveCandidate.json` only when the correction result records completed native acceptance for the exact checkout revision.

Use the existing research CLI route to execute saved failure inference:

```sh
kit research --root CHECKOUT encoder-round-trip infer-failure --failure FAILED_RESULT --feature family:extrude:boss-base-extrude --scope p03-blind-boss.solidworks --output NEW_DIRECTORY
kit research --root CHECKOUT encoder-round-trip repair-failure --result FAILED_RESULT --plan APPROVED_PLAN --output NEW_DIRECTORY
```

The inference route runs deterministic workers against its reviewed pinned corpus.
Its receipt does not establish a new writer rule or replace independent held-out measurements.

The reader-writer inference feature `solidworks:saved-carrier-dispatch` selects scope `solidworks-saved-carrier-dispatch` and the existing loader-traced current-partition carriers. It uses a separate `inference.native-layout` receipt, starts no CAD process, and refuses already mapped/no-op dispatch. See [the assessment contract](../Changes/Research/Encoder/Correction/NativeCarrierFailureAssessment.md).

For repeated source/template reader-writer batches, use the [durable desktop controller](../Changes/Research/Encoder/Desktop/ContinuousReaderWriterBatches.md). It retains separate finite batch results, draining controls and sealed resume evidence. Catalogue continuation remains a separate command.

## Run the iterative investigator

Checked upgrades retain a durable progress index and bounded `progress_history` pages across archived scopes.
Use `--admit-objective DIGEST` with `--upgrade-from OLD_REVISION` only for an operator-prepared objective update.
The digest binds the previous configuration, checked new revision and exact objective.
Native pins, ledger, evidence and authorization remain immutable.
See [objective admission and checkout verification](../Changes/Research/Investigator/DurableInvestigatorProgress.md).

Use `kit research --root CHECKOUT investigator --config PROFILE run` for explicitly authorized iterative research.
Use the same command with `status` or `pause` for durable process inspection and draining.
The private profile pins controller source, native executor, evidence, shared charges and model authorization.
See [configuration, host tools and acceptance limits](../Changes/Research/Investigator/TypedResearchInvestigator.md).

Use `resume`, then `run --upgrade-from OLD_REVISION`, for an explicitly checked controller-only upgrade in the same private run.
Change only `controller_revision`; keep decoder source, native pins, evidence, ledger and authorization unchanged.
The controller retains earlier source proposals and the existing native owner.

Progressive execution now has separate, source-pinned checkpoint publication and investigator admissions. `EncoderRoundTrip/ProgressiveEvidence.py` publishes verified discovery groups to the existing decoder pool before a whole native batch finishes. `EncoderRoundTrip/InvestigationFeed.py` preflights the bounded caught-property guard and admits only a new semantic question to `InvestigationPool`; it preserves the original repair proposal, consent and cumulative ledger. `replay_rejection` exposes allowlisted guard facts only after unchanged neutral replay and independently verified discovery capture. Equivalent custody snapshots reuse one retry reservation. See [checkpoint publication](../Changes/Research/Investigator/ProgressiveCheckpointEvidence.md), [guard acquisition](../Changes/Research/Investigator/FirstGuardDiagnostics.md), and [independent pool](../Changes/Research/Investigator/IndependentInvestigationPool.md). These are research workflow contracts, not CAD format acceptance.
## Inspect retained mirror-body source fields

Use the [retained mirror decoder](../Changes/Research/Readers/SolidWorks/Mirror/RetainedMirrorBodyDecoder.md) for the bounded offline body-mirror recipe.
Its research callable follows the source body's atom ownership and the actual datum reference.
The separate verifier compares all 18 retained cases through the existing receipt and bundle checks.
Native conversion acceptance remains unestablished.

## Qualification-only sketch relations

Select the [16 written relation cases](../../re/automation/Acceptance/RelationCapture/Cases.json) through `--authoring-cases` with `--capture-mode qualification --authoring-grid baseline`.
Use `--prepare-only` for offline planning. Native execution requires the existing owner's authorized host.
The [relation capture entry](../Changes/Research/Builders/SolidWorksRelationCapture.md) describes native operand and solved-geometry verification.
These fixtures have no exposed driving parameters. Native authoring and reopened observations remain unqualified until controlled capture completes.
