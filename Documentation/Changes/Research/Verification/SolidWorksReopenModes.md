# SOLIDWORKS reopen mode comparison

One P03 pair passed the existing native verifier in both modes. Collected model values agreed within tolerance, and the recovered decoder fields agreed after matching stable identities. The saved files were not byte-identical. Unclassified binary differences and missing measurements prevent a complete semantic-equivalence claim.

The [sanitized evidence summary](../../../Reference/Research/Verification/ReopenModeComparison.json) binds configurations, measurements, local receipts and comparison methods. This evidence does not justify changing [criterion C7](../../../Reference/Operations/CadSuccessCriteria.md).

## Scope and method

Task `A08c-ReopenModeComparison` belongs to the delegated Codex research agent and project item `PVTI_lADOFJcHKs4BtfoKzhQikUQ`. Its broader twelve-case experiment remains In Progress. The coordinator narrowed the resumed delivery to one uninterrupted P03 B compared with retained, reverified A, followed by immediate release for the successor canary. That bounded native run is complete. Eleven other pairs and all three independent fresh repeats remain open.

Both runs used source `b374870f3ad569d60066ebb29b9b2ab8d777b672`, application build `34.4.1`, executable version `34.4.1.1011`, and P03 with width `46.3705 mm`, height `20 mm`, depth `10 mm`, XY basis, positive direction and blind termination. Configuration SHA-256: `339b3a98986eea4b54f09c86dede784c5e448fa0a2ef8b782119639a7009fca5`.

A used existing `fresh_process` desktop capture, group size one and one worker. B used the existing `document_reopen` routine owner. Host settings matched interrupted B except for its fresh output queue. Local wrappers supplied resource gates and identity-bound stall observation without new CAD API calls. The operator allowed 1200 seconds for an unresponsive owned instance to recover.

## Per-part result

Wall times include preparation, startup, native work, verification and owned cleanup. A-repeat results are unavailable; the historical comparison below is supplemental.

| Part | Recipe                | A: fresh process                 | B: same process               | A repeat    |
| ---- | --------------------- | -------------------------------- | ----------------------------- | ----------- |
| 1    | P03                   | Verified; 1413.937 s; 2 launches | Verified; 637.548 s; 1 launch | Not run     |
| 2    | P01                   | Not run                          | Not run                       | Unscheduled |
| 3    | P04                   | Not run                          | Not run                       | Unscheduled |
| 4    | P02                   | Not run                          | Not run                       | Not run     |
| 5    | revolve-midplane      | Not run                          | Not run                       | Not run     |
| 6    | revolve-two-direction | Not run                          | Not run                       | Unscheduled |
| 7    | move-body             | Not run                          | Not run                       | Unscheduled |
| 8    | extrude-midplane      | Not run                          | Not run                       | Unscheduled |
| 9    | extrude-two-direction | Not run                          | Not run                       | Unscheduled |
| 10   | extrude-offset-start  | Not run                          | Not run                       | Unscheduled |
| 11   | extrude-up-to         | Not run                          | Not run                       | Unscheduled |
| 12   | mirror-body           | Not run                          | Not run                       | Unscheduled |

Both modes passed controls, independent edits, restoration, rebuild checks, variants and readback of all eight saved archives. The baseline had one solid body, 25 feature-tree nodes, three driving dimensions and center of mass `[23.18525, 10, 5] mm`. A reported volume `9274.100000000002 mm³`; B reported `9274.1 mm³`.

B's routine receipt proves an actual same-process reopen: authoring and reopening both used PID `4260`, creation time `134414679405646373`. The baseline was unloaded, no document remained before reopening, and its saved hash remained unchanged. The process exited normally with code zero. Custody was released immediately with an empty native-process inventory; no further comparison work was started.

## Timing and stalls

| Observation                     |          A |             B |
| ------------------------------- | ---------: | ------------: |
| Native baseline authoring stage |  720.182 s |     597.754 s |
| Native baseline reopen stage    |  631.892 s |       1.568 s |
| Build window unresponsiveness   |  707.755 s |     587.788 s |
| Reopen window unresponsiveness  |  622.399 s | None observed |
| Total measured wall time        | 1413.937 s |     637.548 s |
| Native launches                 |          2 |             1 |

All listed stalls recovered without termination. A also had a 0.518-second startup window-state transient. The observed total wall ratio was 2.218, but this is one sequential pair rather than a repeated benchmark. B ran after an intervening canary. The existing paths also differ in control instrumentation and shutdown: A uses retained desktop controls and owned force-stop; B uses routine controls and normal shutdown. The result is consistent with avoiding a first-operation stall on B's reopen, without establishing its cause or frequency.

The minimum observed free physical memory was 6.545 GiB during the original measured session and 10.658 GiB during resumed B, above the 4.5 GiB floor. Every measured owned process was identified by PID and creation time. The canary owner explicitly released the host before B began.

## Native differences

The full observation comparison retained 21 literal differences:

- Seven numerical differences were within relative tolerance `1e-9` and absolute tolerance `1e-6`: baseline and reopened volume differed by `1.8189894035458565e-12 mm³`, and five stock-control center-of-mass fields differed by at most `1.7763568394002505e-15 mm`
- Eight fields described different control paths: A recorded retained read-only controls without an open call; B recorded zero open errors and warnings
- Six unsaved dimension full names contained different generated `PartN.Part` document suffixes in the YZ-plane and negative-direction variants; stable dimension names, features, values and all corresponding persisted readback dimension objects agreed exactly

No difference was observed in the remaining collected feature, driving-parameter, geometry or rebuild-state fields. These classifications do not make the literal observations identical.

## Saved bytes and decoded output

All eight A/B archive pairs differed in bytes, with 19 or 20 changed decompressed streams per pair. Creation and modification timestamps explain `docProps/core.xml`. The other binary-stream differences remain unclassified; they are neither proven semantic differences nor proven metadata-only noise.

| Saved archive          | Raw decoded JSON differences | Recovered model residual differences |
| ---------------------- | ---------------------------: | -----------------------------------: |
| baseline-a             |                           25 |                                    0 |
| baseline-b             |                           82 |                                    0 |
| direction-negative     |                           25 |                                    0 |
| edit-depth_mm-11       |                           82 |                                    0 |
| edit-height_mm-22      |                           82 |                                    0 |
| edit-width_mm-51.00755 |                           82 |                                    0 |
| plane-yz               |                           73 |                                    0 |
| units-inch             |                           94 |                                    0 |

Strict public-reader output was deterministic for each file, with 54 unresolved evidence items per decode. Raw differences included file identity, provenance, opaque native records, byte locations and reordered collections. The comparison matched unique parameter and constraint IDs, feature dimension names and parameter-ID collections. It compared all other recovered model fields exactly while retaining provenance, raw bytes and byte-address differences separately. This analysis changed neither decoded documents nor their unqualified status; it is not a decoder rule or proof of complete semantics.

A supplemental historical fresh-build comparison at the same input found only the same tiny native volume delta, 20 changed decompressed streams and 25 raw JSON differences. It is not the requested independent fresh-repeat noise floor. Unknown binary differences in either comparison remain unresolved.

## Limits and retained attempts

The legacy P01–P04 collector omits surface area, bounding box, mass and inertia. Program recipes add bounds and detailed operation and parameter readback, but do not expose a complete mass-property vector. These missing measurements, opaque records, the small sample and absent fresh repeats prevent a general equivalence conclusion.

The original B remains preserved: it was canceled for canary priority during building, before its first baseline save, after 450.625 seconds total and 425.057 seconds of observed unresponsiveness. Its cleanup error followed explicit cancellation and does not establish a model rejection. It is excluded from the A/B timing ratio. A separate retained setup probe failed in 1.360 seconds when the local wrapper passed a `PyHANDLE` directly to `ctypes`; its one launch lacked a persisted identity receipt, and the inventory was empty after the isolated runner exited. Corrected measured attempts retained identity receipts.

## Conclusion and publication boundary

On this P03 pair, same-process reopening was indistinguishable in collected model behavior within tolerance and in the recovered model projection. It differed in saved bytes, provenance, collection order, generated unsaved names, timing and launches. Full-file semantic equivalence and generalization to other parts remain unqualified. No criteria change is proposed; C7 remains unchanged.

Only this note and its sanitized JSON summary are published. Raw CAD, decoded documents, native logs and local wrappers remain on the authorized host. No guard state, cohort, ledger or vendor binary is included. Native product acceptance, portable completeness and conversion qualification are not claimed. Formatting and artifact checks are publication checks, not substitutes for remote CI or the unfinished broader experiment.
