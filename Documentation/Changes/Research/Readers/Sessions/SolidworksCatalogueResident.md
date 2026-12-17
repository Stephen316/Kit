# Resident reader in the SOLIDWORKS catalogue

`kit run solidworks` now owns one resident SDK reader during each supervisor invocation.
Controller rescan workers and native-authoring decode workers send their SOLIDWORKS jobs to that reader.
Fusion decoding retains its existing worker execution.
The selected checkout includes the resident reader dependency from PR #461 and the semantic repairs from PR #459.

## Use

Update the trusted research checkout and reinstall the CLI from that revision.
Ensure the saved run preset selects that checkout.
Run `kit run solidworks` with the existing catalogue or authoring options.
No additional user option is required.
The existing native host, application licensing and readiness requirements remain applicable.

The run retains `SolidworksReaderSession.json` with the reader PID, SDK revision, initialization count, request count and shutdown outcome.
Each accepted worker result records its reader identity and request ID.
Individual invocation records remain under `ReaderSessions/`.
Pause and exit close the owned reader.
Resume creates a new reader against the same required source revision.
The normal catalogue pause drains active claims; an explicit supervisor pool pause cancels its live claim and stops the owned reader. The owner [replaces that stopped reader before the next live claim](ResidentClaimRecovery.md).
Queued requests require a live matching worker and controller claim.
Results remain staged until source, deadline and claim checks pass.
Acknowledged requests leave the active mailbox, so completed work is not rescanned on every poll.

## Boundaries

The run uses a private filesystem mailbox below its output directory.
Workers retain their ordinary controller sessions, input fingerprints, result validation and receipt intake.
Only scheduled SOLIDWORKS rescan and capture-decoding jobs inside the owned supervisor sessions can reach the reader.
Requests retain their controller deadlines.
The resident process retains each active decoder runner's memory limit and records its separate peak memory.
Initialization is measured before the ready frame.
The derived supervisor config reserves the resident cap in addition to the effective user reserve.
The [capacity fixture repair](CatalogueCapacityFixture.md) preserves the existing progress contract while accounting for that shared reservation.
Worker adaptive memory history continues to describe proxy processes; the separate reservation is deliberately conservative.
SDK, format-data, reader-tool, research-source or checkout revision drift stops the reader.
There is no automatic process restart or fallback after a fatal failure. Claim cancellation has a separate bounded replacement path; it does not relax source or memory checks.
Saved supervisor configuration remains unchanged; each invocation uses a derived private registry.

Catalogue entries without executable recipes remain visible as blocked work.
Exit status 2 continues to mean incomplete coverage.
Native verification still records separate measurements, controls and semantic comparisons.
Reader reuse does not establish support for additional CAD features or qualify native writers.

## Verification

At source revision `681691cbeb88232819caaa7998301c188a0bfce1`, ten reader process checks passed.
Eight real P03 controller rescans matched independent ordinary SDK hashes through one reader, with a measured peak of 144064512 bytes and clean shutdown.
The fresh-process discovery authoring run accepted all eight executable native cases and all 70 saved CAD archives.
Its eight decode jobs used reader PID 7548, one initialization and clean exit, with a measured peak of 243728384 bytes.
Independent ordinary SDK reads matched all 70 recorded results.
Six deliberately corrupted native evidence variants were rejected by the complete native verifier.

The overall command returned exit 2 and `coverage_incomplete`: 575 feature entries lack authoring recipes and ten entries retain unresolved source semantics.
These are eight distinct discovery cases serving ten feature entries, not a held-out qualification campaign.
Native authoring acceptance does not qualify a Kit writer or establish portable semantic completeness.
The original rejected face-supported-circle run and occupied-oracle controls remain separate from successful fresh-process evidence.
The corrected collector records authored contour ownership separately from support-face regions while preserving geometry, area and lifecycle assertions.
See [the native profile gotcha](../../../../Gotchas/Research/Workers/Verification/FaceSupportedSketchRegions.md).
The [source-bound evidence and verifier](../../../../../re/automation/Acceptance/CatalogueResident20261203/README.md) retain the original CAD files, receipts, controls and controller results.
Later cancellation and memory-lifetime repairs have separate process regression evidence; the recorded native campaign remains bound to its stated source revision.
All 13 pinned reader compatibility checks passed at `9fe5a9f61dfa5d8bb2ec20c702316d8aa9799b9c`, including the actual installed-command controller probe, startup budget, abandoned claims and active pool pause.
The native repeat at that revision refused an occupied shared oracle after three attempts and verified no native samples; it is retained as a blocked outcome rather than acceptance.
At `519bae0d1f2c53a460b52136d1a48c310d5d45d1`, eight new real controller decode jobs consumed the prior genuine accepted native bundles through one reader, with 70 exact ordinary SDK comparisons, clean shutdown and unchanged prior capture receipts.
This verifies the repaired capture-decoding path against recorded native inputs without claiming a new native capture.
See [the reader ownership gotcha](../../../../Gotchas/Research/Supervisor/Readers/ResidentReaderOwnsDecoderLifetime.md).
Current-head hosted CI, configured review and merge-group acceptance remain separate gates.
Task `SolidWorksCatalogueResident` records ownership, dependencies and the exit condition in [planning links](../../../../Planning/Links.json).

## Conflict repair on 4 December 2026

Integrated main `8c1b6e8c5aee5a0190730d8507cdb34f1739e17b`, preserving both planning histories and the original bounded implementation. Refreshed the live PR inventory and regenerated all planning views from the combined sources. The UTF-8 generation and deterministic freshness check passed. Native project Status, Agent, Runner and delivery were synchronized and read back. No local tests or fresh CAD qualification were run for this planning repair. Current-head remote CI and configured review remain required; merge-group acceptance is deferred pending an administrator merge request.

Also removed the verifier's two unused imports and documented the expected process-group exit race reported in the three open quality threads. Runtime behavior and existing acceptance assertions remain unchanged.

## Integration after PR461 merged

Integrated main `d3430fa4d61ada0138ab85e0177536bb576bec3a` after the resident-reader delivery merged. Preserved the current main planning records and this PR's separate bounded scope. Complete earlier observations and conflict dispositions are retained in `re/automation/Acceptance/CatalogueResident20261203/ConflictRepairs.json`. Regenerated planning views are verified against the combined sources; no fresh native CAD qualification is claimed. Current-head remote CI and configured review remain required.

Incoming reader files exactly match the previously integrated resident-reader revision `5f9d11061147740aa32c96516c3e9cf2fdee32cc`. The resolution retains the catalogue extension, inference ownership checks, request deadlines, memory callbacks and process-group cleanup, together with the resident session contract and both command-line guide sections.

## Integration after PR463 merged

Integrated main `2fa6359ee45503036edca9e45bc1b53b56ed593f` after the serial campaign merged, preserving its bounded records and this PR's separate scope. `re/automation/Acceptance/CatalogueResident20261203/ConflictRepairs.json` retains every previous task field, contract, revision, measurement and unresolved requirement. The planning index links that complete record and stays within the unchanged review source limit. Generated views are rebuilt from the combined sources. The implementation and acceptance gates are unchanged; fresh current-head CI and configured review remain required.

## Sequential queue integration

Integrated main `024d4a4e4e8b9c697923ea608a52da2f9d409433` after the decoder-baseline delivery merged. Both planning inventories and the current SDK scope records are preserved; generated views are rebuilt from those sources. The catalogue implementation is unchanged. This delivery enters the native queue before the remaining saved-edit PR is updated from its merged base, avoiding a shared planning-file collision between those selected deliveries. Existing source limits, CI, review and queue acceptance gates remain unchanged.
