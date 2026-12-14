# Retained owner evidence for the investigator

Task `A08-RetainedOwnerOperator` adds a read-only operator boundary to the persistent investigator.
It depends on PRs #541, #542, #543 and repaired #544.
The operator pins #544 at `2c9fe40b09ccdcee2284fca683a5590dee8ec431`.

## Configuration and use

The existing private `loader` descriptor accepts an additive `retained` object.
Its fields are `descriptor` and `sha256`.
The digest covers the exact private descriptor bytes.
Keep this descriptor and its referenced artifacts outside repository checkouts.

The private descriptor contains `schema`, `source_root`, `source_revision`, `source_sha256`, `budget`, and `attempts`.
`source_sha256` pins the exact working bytes of Host.py, Pe.py, Process.py, Validate.py and OwnerTrace.java.
The source revision independently pins their Git objects.
Working source must match those objects after CRLF normalization, while its raw digest must match the separate byte pin.
No source or signed receipt is rewritten to normalize line endings.

`budget` contains `path`, `sha256`, `actions`, and `limit`.
The pinned budget record retains the original combined attempt ledger.
Both counts must equal 24, including earlier failed attempts.
Each `attempts` entry contains `config`, `config_sha256`, `state_sha256`, `key_sha256`, and `snapshot_sha256`.
The host authenticates the original state with its existing private HMAC key.
It checks the binding, target, root snapshot, source manifest, dossier hashes, receipt hashes and sealed handles.
Duplicate stores, changed artifacts, escaped paths and invalid signatures refuse admission.
It never invokes the OwnerTrace host, initializes an attempt or launches an analyzer.

For an existing campaign, prepare a separate upgraded profile with the original inputs and the additive retained descriptor.
Use the checked controller upgrade with `--upgrade-from` and `--admit-retained`.
The admission value is the investigator canonical digest of the new `retained` object.
Admission validates the boundary before campaign persistence.
The upgrade preserves the native host, authorization, shared ledger, objective and existing loader binding.
This delivery prepares a local handoff only. It does not resume a model or change the campaign.

## Model contracts

`loader_capability` returns opaque handles, kinds, hops, quarantine counts and the exhausted combined budget.
`loader_follow` accepts only `handle` and `relation`.
Relations are `containing_procedure`, `callers`, `callees`, `data_xrefs`, and `serializer_slot5`.
`loader_field_summary` accepts only `handle` and `facet`.
Facets are `archive_reads`, `member_access`, `version_gates`, and `fixups`.
Models cannot select addresses, names, private paths, commands or source stores.
Returned projections omit instruction sites and class names.

The host returns authenticated cached edges only when the complete historical source manifest matches the repaired source pins.
It quarantines older receipts, including their PE-class provenance claims.
It never signs an old receipt again or labels it repaired.
Separately authenticated structured dossiers can supply field projections with their original evidence digest and explicit receipt quarantine.
Historical xrefs without a data-reference type remain quarantined and are excluded from field validation.
No data-reference claim is inferred from that missing field.

Missing dossiers and uncached edges return `capability_unavailable` with the exact missing operation and exhausted-budget reason.
Quarantined receipts report their quarantine reason.
The original inventory query path also refuses execution when this retained boundary is bound.
No new action budget or provider fallback is available.

## Verification and limits

Nine fresh interpreter scenarios passed through the actual typed broker and loader boundary with independently authored protocol artifacts.
They cover cached field projections, repaired fixture edges, old-receipt quarantine, independent HMAC verification, changed artifacts and invalid model requests.
They verify that retained fixture files remain byte-identical across read operations.
The existing inventory process fixture also passed its twelve scenarios.
The registered process case passed in 31.71 seconds at `648dbafbdc21530bbdeb482b102b501935c87ac3`.
The existing planner and report verified completeness for this one-case selection.
Complete candidate acceptance remains unexecuted.

The real retained-evidence check returned 20 field projections and quarantined 14 historical receipts.
It reported 55 unavailable follow operations and preserved all 3,980 checked private files byte-for-byte.
The original combined attempt remains exhausted at 24 actions: 16 in the two retained states and eight earlier charges.
No model, analyzer or native process was launched.
The task evidence record retains the exact source hashes and proof digest.
Protocol fixtures establish boundary behavior, not new format evidence.

The `+0x58` and `+0x60` candidates remain partial.
The active display-to-driving-parameter join remains unproven.
Numeric comparisons are not authenticated version gates, and stores are not authenticated fixup branches.
The earlier retained boss receipt records resident-reader cancellation, not a depth decoder rejection.
Authored sketch relation qualification and vendor-runtime corroboration remain missing.
There is no demonstrated decoder defect, passing retained boss control, new decoder rule or CAD acceptance in this delivery.
Current-head CI, configured approval and merge-group acceptance remain unavailable or pending.

See the [receipt quarantine gotcha](../../../Gotchas/Research/Investigator/HistoricalOwnerReceiptsRequireQuarantine.md).

Independent P1/P2 review found two selection/reporting gaps. Handles now expose a sanitized subject label, stable subject identity, authenticated primary-class or primary-vtable-slot relationship, and available cached operations. This metadata comes from the pinned root snapshot; an unresolved relationship stays explicit. Follow responses preserve nonselectable data-reference rows. Other omitted row shapes are counted and force truncation, so an empty response cannot silently claim complete cached evidence.

The revised process fixture passed 11 retained scenarios plus the 12 inventory scenarios, including subject selection, alias identity, cached operations, nonselectable references and explicit omission. No model, analyzer or CAD process ran. See [subject identity](../../../Gotchas/Research/Investigator/RetainedHandlesNeedSubjectIdentity.md) and [nonselectable references](../../../Gotchas/Research/Investigator/RetainedDataReferencesAreNotHandles.md).

The registered planner/shard/report check passed in 30.01 seconds at `8f359e7475e241c034f0d37bb2a0f02b06493424`. An actual retained-evidence check verified 23 handles, five archive-read projections and stable root aliases without changing the saved campaign or its 166 model charges. The first local suite attempt correctly rejected a stale task-owned test checkout; aligning that clean checkout with the candidate resolved the setup mismatch without weakening the check.
