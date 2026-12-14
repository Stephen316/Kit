# Continuous SOLIDWORKS catalogue runs and desktop batches

The bare `kit run --root CHECKOUT solidworks` command selects the continuous catalogue programme when that checkout supplies this implementation. It selects the bundled SOLIDWORKS catalogue, a new output directory below `~/.kit/Runs`, and a 3,600-second chunk target. Explicit arguments and saved presets can supply the native host, authoring cases, worker limits and output directory. `--max-seconds` from older presets caps the chunk target. Targets from 1 to 3,600 seconds leave time for active native operations to drain under the separate supervisor limit. Existing older checkouts retain their catalogue entry point.

Start the SOLIDWORKS catalogue programme with a trusted checkout, a pinned catalogue, and a new output directory outside the checkout.

```powershell
kit run --root $checkout solidworks --programme --directory $run --catalogue $catalogue --solidworks-sha256 $catalogueHash
```

The programme starts draining the active catalogue chunk after 3600 seconds. A chunk can finish early when the scheduler runs out of eligible work, or run longer while active jobs finish. The next chunk resumes the same catalogue ledger with its prerequisites, worker results, and receipts. The existing catalogue options configure native workers, authoring, resources, and offline worker limits.

With `--author-samples`, each chunk admits up to 60 planned SOLIDWORKS cases. A shared capture and its dependent decode count each case once. Native groups enter the chunk together and additional cases remain pending in the same ledger. Use `--chunk-cases` to choose a lower cap. An offline catalogue run without native authoring uses the time budget and its existing job scheduler.

```powershell
kit run --root $checkout solidworks --programme --directory $run --pause
kit run --root $checkout solidworks --programme --directory $run --resume
kit run --root $checkout solidworks --programme --directory $run --stop
```

Pause and stop drain active operations and prevent the programme from starting another chunk. Pause can be resumed with the original checkout and run directory. Stop closes that programme. Completed coverage, a failed chunk, or repeated early completion without progress also ends the run. The programme directory contains each chunk's receipt and a hashed copy of its authenticated catalogue report. Resume recovers the latest sealed receipt if the process stopped before updating the current status. The live worker logs and ledger are in its `Catalogue` subdirectory.

The same CLI can start an independent desktop reader/writer batch using source, template, and depth arguments. For an implicit root, the saved preset selects the trusted checkout. See [desktop preset routing](SolidworksDesktopPresetRouting.md).

```powershell
kit run --root $checkout solidworks --source $source --template $template --output $output --depth-mm 2.37 --depth-mm 3.83
```

The desktop batch starts with six native slots, one builder, up to 24 trials in a wave, 12 files per builder, 16 per editor and 24 per fresh verifier. It uses streamed preparation, phased reopen, source caching and recovery recording for new batches. Resource admission checks CPU, physical memory and Windows commit headroom. Explicit batch options override these starting values. The equivalent `kit research --root CHECKOUT encoder-round-trip solidworks-batch` command is also available.

The catalogue uses its existing native evidence and verification paths. The encoder round-trip batch independently supports pinned writer-generated SOLIDWORKS parts within its measured extrusion cohort. Its benchmark receipts cover that cohort. See the [desktop batch command](../SolidworksDesktopReaderWriterBatch.md) and [catalogue setup](../../../../Tasks/ResearchCommandLine.md#run-a-cad-catalogue-with-optional-advice).

The [installed reader-session probe](CatalogueReaderProgrammeEvidence.md) validates the programme envelope and final snapshot before reading its nested catalogue evidence.

## Measured catalogue execution

The licensed desktop run used source revision `0f151e86505684667b610f03a4f25ca50dbb7fd9` and explicit `fresh_process` verification on 2026-12-04.
The first chunk selected 60 cases and took 3,222.316 seconds.
The programme automatically selected the remaining two cases in its second chunk, which took 174.987 seconds.
All 62 samples passed native verification, with zero native rejections and no reported supervisor failures.
The combined chunk time was 3,397.303 seconds.

All 62 decode results remained unresolved.
The programme ended as `blocked` because its authoring jobs had settled with unresolved coverage.
It did not launch an empty third native chunk.
These observations establish the recorded controller and native capture behavior, not portable completeness or conversion acceptance.
The [source-bound run record](../../../../../re/automation/Acceptance/SolidworksCatalogue20261204/FreshRun.json) retains the original chunk receipts and report digests.
The full ledger and native observations remain in the recorded local output directory.

## Controls after checkout changes

Pause and stop continue to validate the saved plan schema and source-root identity, then write their drain markers even if that checkout has advanced to another Git revision. They do not execute another chunk or rewrite the saved source pin. Start, resume and automatic chunk continuation retain exact revision enforcement.

Three real-process integration checks passed locally: pause after a real Git commit transition, stop after that transition, and existing exhausted-work settlement. Both control cases verify the unchanged saved plan, the native-catalogue pause marker, refusal to resume at the changed revision and absence of a new chunk log. No CAD application was launched and native acceptance was not repeated. Current-head CI, configured review and merge-queue acceptance remain required. See [the revision-drift gotcha](../../../../Gotchas/Research/Workers/SolidWorks/Verification/ProgrammeControlRevisionDrift.md).

## Saved programme routing

Resume and control preserve recorded capture-priority bindings instead of automatically treating an offline saved programme as native capture work. An explicit capture-priority request remains available. A separate programme process with a stubbed catalogue boundary checked offline resume, explicit capture priority and recorded capture priority; no CAD was launched. [Routing gotcha](../../../../Gotchas/Research/Supervisor/Investigator/OfflineResumeCapturePriority.md).
