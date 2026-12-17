# Capture acceptance boundary

`BuildGuardCandidate.py` prepares a candidate from an exact SHA-256-bound guard baseline.
It writes a new file exclusively and never deploys, stops, or restarts a guard.
The transformation preserves the original control flow and all admission, progress,
publication, host fallback, ownership, and source/configuration checks.

```powershell
python -B BuildGuardCandidate.py --guard <archived-guard> --sha256 <baseline-sha256> --output <unused-candidate-file>
python -B CheckAutoGate.py <unused-smoke-directory>
```

The guard modules must be installed beside the candidate. Existing `ParallelHost`,
`PublishStatus`, and `SharedStatus` remain unchanged. The source pin used for generated
cohorts must contain this revision's supervisor admission handshake. Startup refuses
any nonhistorical cohort whose pinned supervisor lacks it. Never alter an immutable
checkout or a sealed cohort's source pin to satisfy that check.

## Native acceptance policy

Each completed batch's content-addressed result points to its hash-verified native
report. Each distinct canonical case contributes once per source pin; replaying a
report or retrying the same case cannot inflate the observations. Presence of
`native_rejection`, including an empty reason, means rejection. This gate does not
reinterpret geometry or numeric-transport failures as acceptance.

Three or more distinct observations on one source pin and a strict majority rejected
exclude the recipe. Three observations prevent a single case or duplicate retry from
excluding an entire variant; a majority avoids allowing isolated successes to conceal
a systematic failure. The incident thin recipe had six measured rejections, satisfying
both conditions. Its two-direction recipe had one observation in the supplied first
batch, which is insufficient. The same evidence had three midplane rejections in five
cases; the gate must retain those failures even if later diagnosis changes the source.
The threshold is an operational queue policy, not statistical or CAD qualification.

Future generated cohorts select only recipes with at least three recorded accepted
cases and more acceptances than rejections, or an accepted repair canary for their
exact source pin. P05 remains reserved. Cut-revolve remains excluded until its own
repair canary passes. Exclusion receipts retain reason, counts, source and report.

Every managed supervisor compares its latest completed-capture token with
`CaptureAdmission.json` before claiming the native pool. A newly completed batch
therefore waits for evidence evaluation. Other pools keep claiming decoder work.
The guard acknowledges the same snapshot it evaluates, closing the report/publication
race. Managed cohorts retain the existing one-batch native pool capacity.

If more than half of the cases in pending batches are ineligible, the guard holds
native admission, waits for zero open attempts and zero native processes, records the
cohort as superseded and lets its accepted decoder work finish. Queued capture jobs,
sealed files and source pins remain intact. The original refill path then prepares a
passing successor with its original progress, disk, memory, host and supervisor limits.
If no measured passing recipe exists, generation refuses explicitly. Superseded capture
admission remains held across restarts; resumption is an explicit custody operation.

## Verification schedule

Deployment configuration may add `native_canaries`, each with `id`, `source_root`,
`source_pin`, `fix_pins`, `host`, `host_sha256`, `cases`, `cases_sha256`, `output`,
and `variants`. All paths are operator-local and must remain outside the PR.
`cases` is a JSON list in the native batch API's existing case schema. `output`
must be unused. Each variant needs at least three fresh-process accepted cases.
Each declared fix commit must be an ancestor of the pinned canary source.

The guard holds every managed capture pool, waits for zero open attempts and no native
process, checks the 7 GiB admission and 50 GiB free-disk floors, then launches
`CanaryWorker.py`. That worker calls the existing native batch
path, which acquires `Local\KitResearchControllerOracle` itself. The parent must not
hold that mutex while waiting for the worker: that would deadlock the existing child
admission. It checks case and host hashes, exact clean source, three/five workers,
fresh-process mode and the bounded 1800-second oracle wait. It retains stdout, stderr
and reports; acceptance and report digest are persisted. The scheduler uses the
guard's selected host rung; an incident-one host cannot pass the canary's three/five
worker requirement. Failed canaries stay excluded.
A crashed guard with a running canary receipt holds admission for manual custody
reconciliation; it never duplicates the canary. Successful repair acceptance enables
only the measured source pin. Three new cases with majority rejection revoke it.

## Stopped-guard deployment draft

1. Wait until the operational handover has completed. Do not deploy concurrently.
2. At a later naturally stopped guard, archive deployment, status, logs, receipts,
   source/config hashes, original launch/refill baselines and counters. Read ledgers
   only through SQLite read-only URIs and status only with read/write/delete sharing.
3. Inventory current process identities and ancestry. Preserve every owner. Complete
   new identity-bound adoption for survivors; never reuse an old incident's identities.
4. Noncooperative pinned cohorts must drain naturally and be retained as historical
   before this candidate can start. Do not relabel an active cohort to pass startup.
   Prepare new cohorts on a clean pin containing this change. Preserve sealed bytes.
5. Run both process smokes with the pinned interpreter. Build a candidate against the
   archived guard hash. Inspect the complete candidate diff and compile it. Confirm
   all unchanged controls, including 5 -> 3 -> incident-1, two-supervisor ceiling,
   two controller workers, 5120 MiB reserve, 7 GiB admission and 50 GiB refill floors,
   publication retries, reserved identities and both no-progress baselines.
6. Configure hash-bound canaries on fix-bearing pins using new output directories.
   Do not reuse a completed native output or infer success from process exit alone.
7. Only with the guard stopped and custody proved, install the candidate and modules,
   preserve existing publishers and wrapper, and seal the updated deployment/adoption
   receipts. Start detached through the established native process-creation procedure.
8. Verify advancing shared-read status, exact adopted identities, sealed hashes,
   admission tokens, decoder progress, canary receipts and successor selection.
   This is future operating evidence; the offline smoke does not establish CAD acceptance.

## Combined core integration and mixed cohorts

PatchAutoGuard transforms the already custody- and memory-patched core guard, retaining the pass-only successor selector.
The controller consults CaptureAdmission inside its claim transaction. Held native jobs bind immutable definition hashes and a completed-report token.
Passing-only batches and decoder pools continue. A batch that mixes held and passing cases is held as a whole; sealed definitions are never rewritten.
When no eligible native batch remains, the cohort supersedes only at a zero-open-attempt and zero-native boundary, retaining hold receipts.
Future cohorts refill with passing variants. The status exposes held_variants with source, counts and reason.
Historical acceptance does not qualify a different pin. Excluded recipes return only through clean fix-bearing source-bound canaries.
An accepted exact-source canary can enable the existing successor selector for that repaired variant; new majority rejection revokes it.
Canaries retain fresh-process and measured-memory admission through seven workers. A canary requiring three or more workers defers during serial probation without holding passing capture.
Failed configuration receives a refusal record instead of stopping all passing work. An unchanged failed canary is not rerun automatically.
The core and follow-up are separate immutable staged bundles. A pre-existing Stop.json from the core drain is accepted by the follow-up at the same natural boundary.
Neither stage is armed by its creation. Native regression canaries and rollback remain mandatory.

### Routine capture for new cohorts

The combined guard derives a content-addressed `document_reopen` host when preparing a new research cohort. The selected desktop host remains the source for fresh canaries and seed acceptance. The routine worker holds the oracle only during its claimed batch. See [routine capture and evidence](../../../../Documentation/Changes/Research/Verification/SolidWorksRoutineCohorts.md).
