# Typed stops: independent research evidence

`TypedStops.py` replays each admitted source in a separate memory- and time-bounded process against a clean, explicitly revision-pinned reader. It walks the manager, configuration header, configuration, and resolved graph using the reader's real complete-stream entry points. Successful rows carry their exact consumed stream boundary. An explicit `BodyUnsupported` at a concrete owner is a typed stop; other exceptions, unsupported generations, incomplete prerequisites, resource failures and successful traversals are not typed stops. Multiple configuration streams are enumerated, but the pinned reader admits only ordinary version-19000 Config-0: additional configurations and other generations are reported as not attempted, not traversed. A stop is the first reached in that stream and is not proof that a particular feature caused it.

Usage from the repository root with Python 3.14:

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/TypedStops.py \
  --reader /tmp/reader753 --store /tmp/typed-stops --limit 20 --timeout 20 --memory-mb 1024 \
  /tmp/full2 /tmp/ladder
```

Inputs can instead be `.SLDPRT` files or folders. Finished run indexes supply original source pins and independently pinned neutral documents for design and feature-type context. Other inputs have unknown designs and families; they are not silently counted as distinct designs. Similar structures use the existing conservative `GapRanking.design` signature without identity hints: it can merge independent designs. Feature types exclude the existing ranker’s housekeeping owners and are whole-document co-occurrences, not proven blocked families. Rank by distinct known designs, then number of co-occurring types, then source count. A source absent from a document remains explicitly uncounted in the design column.

Registered holdout/quarantine paths and hashes, V8, HiddenCanaries, P05 and names containing `revol` are excluded. Path filtering happens before reading sources or neutral documents; the hash check additionally rejects registered copies only after reading them. An unknown renamed copy of a reserved input cannot be recognized before reading without an externally supplied path roster; do not supply such copies. Finished run paths from `/tmp/hoplite/workspace/` are remapped into the current checkout; the parent checkout is never read. Missing or changed sources and document mismatches hold separately.

## Format, integrity and restart

The private store has `queue.json`, `records/<cache-key>.json` and `Ranking.json`. The cache key hashes the source SHA-256, exact reader commit and rule hash; the rule hash covers the collector, reservation manifest and existing grouping dependencies. The record contains `schema_version`, those pins, a checksum of its canonical remaining fields, and `result`. A result records container version, archive generation and an explicit unknown `build` (`null`; no source build is inferred). Every stream row carries `stream` and `status`; successes have `end`, and typed stops carry the failure `offset`, class and schema, enclosing owners with object-map index, tag kind and class-reference index, traversed field kinds/types, branch predicates and selected outcomes, context flags and the original exception. A null is unknown, not a zero. Offsets are relative to the named uncompressed stream. Branches absent from the active traceback are unknown, not proof of no branch. Failure offsets describe the reader cursor, not a claimed native loader boundary.

A single coordinator uses an exclusive store lock; its monotonically assigned discovery order prioritizes oldest pending sources. Existing records, source holds and corrupted records never consume the replay limit; damaged records are held in place rather than overwritten. Each record and ranking is published by fsync plus atomic rename. A killed worker cannot publish a record. Restart using the same inputs and store to reuse completed records and continue pending work. Infrastructure failures are retained as holds; investigate them and use a new store to retry with different resource limits. The record checksum detects accidental corruption, not adversarial tampering. The coordinator and check use POSIX locking/resource limits and are not a Windows implementation.

`Ranking.json` separates per-source outcomes from per-stream success, typed stop, unclassified exception and not-attempted counts. It groups the full stream, class, schema, active fields/branches and flags, error, archive generation, unknown build and reader revision. Each group links specific existing evidence when known or identifies the smallest missing loader fact. Shared dispatch is a hypothesis pending independent corroboration. `moRelation_c` schema 1 belongs to the separate relation owner; this tool reports it without decoding or modifying it. Serializer maps and loader records remain separate from the observed stop and cannot by themselves establish causation or semantic/native acceptance.

## Staged Windows implementation

The operator's staged `TypedFrontier.py` was not available here and no equivalence is asserted. Before installing either version, compare: reader entry points and exact revision/build pins; stream and configuration coverage; first-stop, owner-chain, offset and branch semantics; field/reference evidence; exception and timeout/memory categories; source and document custody and all reserved-input exclusions; design and family deduplication; cache and rule inputs; integrity, corruption handling, atomicity and kill recovery; scheduling fairness and per-wake budgets; Windows process isolation, locking and limits; output schema, size and integration consumers. Resolve discrepancies with independent source-bound traces and process checks. Do not merge or replace the staged file on the strength of similar names or counts.

These are offline research results, not a decoder qualification, a feature-cause diagnosis or native CAD acceptance.

[Folder, imported-body and configuration-property follow-up](../../../../Documentation/Changes/Research/Working/FolderBodyAndPropertyStops.md) records source-bound diagnostic replays and the remaining native evidence needed; it admits no new reader layout.

On Windows 10 or later use Python 3.14 and the locked pywin32 development
extra. The collector acquires an exclusive SQLite store owner and launches each
worker through the existing Windows job launcher with a per-process committed
virtual-memory limit. Linux keeps flock and its address-space limit; these
limits are not equivalent. If the Windows limit cannot be installed, execution
is refused. Use a short local store path and never run Linux and Windows
collectors concurrently on the same store; their locks differ. Windows execution
has not been tested.
