# Reuse writer source decodes and native edge readings

The SOLIDWORKS desktop trial command with `--source-cache on` decodes the writer's
source once during campaign preparation. It saves the canonical neutral bytes in
`WriterSource.json`. Every trial verifies the source, neutral and checkout pins
before generating its reconstruction and edited candidate. Each writer keeps its
own document, prepared inputs, candidate files and replay receipts. With
`--source-cache off`, each writer decodes the original independently.

The native measurement worker reads each supported body edge and indexes its
geometry by its document-scoped persistent reference. It walks the face loops
in native order and reuses the measured endpoints for matching edges. An absent,
unmatched or ambiguous reference takes the direct measurement path. Each
snapshot builds its own index, including after an edit, rebuild or reopen.

A Windows process comparison at one fixed native locator reproduced identical
neutral bytes, both prepared writer inputs, both native candidates and the run
fingerprint. Altering the shared neutral file refused both candidates.

On SOLIDWORKS 2026 build 34.4.1, the measured seven-sided prism had 21 edges.
All 42 face-loop occurrences matched the body index. Six interleaved direct
and six indexed measurements returned identical ordered geometry. Median
measurement time for this body was 0.599 seconds direct and 0.300 seconds
indexed. These times cover the body traversal on this input.

The [24-trial campaign](../../../../../re/automation/Acceptance/DesktopWriterReuse/Measured.json)
at `4b62d9eed` exercised the changes together with trial-grouped fresh
reopens. All 24 writers reused the source. All 96 original cases, 96 fresh
reopens and 48 writer receipts passed, with healthy controls. The campaign
took 742.026 seconds. The first provisional result arrived at 549.900 seconds,
139.365 seconds before the last. Final trial results arrived from 728.144 to
740.477 seconds.

The earlier identical-depth, identical-group-size run took 555.034 seconds.
The host recorded 495 commit-admission wait samples in the new run and 305
in the earlier one. Summed editor process time fell from 493.97 to 407.17
seconds. Summed reopen process time rose from 151.74 to 187.95 seconds.
These process times overlap. The new run took longer overall.
