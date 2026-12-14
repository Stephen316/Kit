# Offline replay of retained SOLIDWORKS catalogue captures

Use `kit research --root CHECKOUT catalogue-replay` to test a reader change on existing catalogue archives.
Supply the authored `CatalogueResult.json`, its expected SHA-256, and a new output directory.
Keep the associated `Store` beside the input report.

The command selects independently verified SOLIDWORKS captures.
Use `--sample` for one recorded sample ID and repeat it for more.
Use `--workers` to select one to eight offline processes.
The default uses one process.

The command reads the content-addressed capture results, native reports, and archive bundles from the retained store.
It checks each byte count and hash.
It checks that the capture, report, and archived observations describe the same case.
It runs the public reader twice with the catalogue decoder options and compares the two outputs.
When an earlier decoder result exists, the command verifies its input bindings and retains the prior findings beside the new findings.
The output includes case results and the current decoder revision and source digests.
Each decoded document is stored inside an unqualified research evidence envelope.
Its `document_json` field preserves the exact neutral wire and its original SHA-256.
The case report also records the envelope SHA-256.
It identifies any unresolved or unsupported archives.
The original report and store stay read-only.
The command uses the recorded native measurements and never starts a CAD process.
Its result preserves the native acceptance and portable completeness boundaries.

See the [command procedure](../../../../Tasks/ResearchCommandLine.md#replay-retained-solidworks-catalogue-archives).

## Verification

A Windows CPython 3.14.6 replay used two offline worker processes.
It processed 62 cases and 570 retained archives in 96.807 seconds at the public CLI boundary.
The replay timer measured 90.162 seconds.
Every neutral document hash matched its previous decoder result.
Every archive retained unresolved findings and an independently bound native observation.
The CLI returned `2` and published all case reports.
An independent audit checked every published case and document hash.
The measured report SHA-256 was `003d4485c2492dc250e5c680cd7d19f9263f8d5abd6342591f7824afd7470081`.
The original catalogue report SHA-256 was `61532b9b3aec16a5a38833a18998a551c17955dada99b7fabed7a6f3dff41a4f`.
This first benchmark preceded the additional controller receipt validation.

Candidate `e88b967500c88d7352facb1a8bb6c5a4767d025f` repeated all 570 archives with controller receipt validation enabled.
It took 97.676 seconds at the CLI boundary and 89.67 seconds in the replay timer.
The independent audit verified all 62 capture and previous decoder receipt references, all output hashes, and all 570 native observation bindings.
The report SHA-256 was `d4ddc80ddafcf220aa1c3446d9f125fb5bd52c58fe0e0236f5d8fae75b676a86`.
The decoder identity SHA-256 was `92a092cb28397a63a40716bf8012744cccf7da976f662a7b9aa693e2ab1ceb40`.
The installed CLI processed one retained P03 archive.
It refused altered catalogue bytes, an altered bundle, an altered controller receipt, and non-independent native observations.
The refusal checks confirmed that the command created no output.
