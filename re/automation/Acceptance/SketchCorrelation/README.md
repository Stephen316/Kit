# Offline native and archive sketch correlation

This research diagnostic consumes parent-authenticated discovery inventory runs.
It never launches CAD, calls an analyzer/model, changes the controller, or promotes
decoded semantics. Read [Findings.md](Findings.md) and [NextProbe.json](NextProbe.json).

Use the existing research corpus/investigator selection receipt to choose retained
discovery inputs. Parent must authenticate their capture lineage and independently
admit each native run. Never inspect sealed values or layout for inference.

The private plan contains `role: "discovery"`, `decoder_root`, its complete
`decoder_revision`, and `runs`. Each run supplies `parent_proof` and
`parent_proof_sha256`. The proof must be one of the parent's admitted #547 first,
repeat or parameter-edit verification records. The tool resolves its exact native
output and re-executes the existing lifecycle/input verifier. It requires the
admitted native source `fe1ac390845b1b192a026cd4dcf6b73e62f410e2` and 305 pins.
These are parent assertions bound to artifact hashes, not an automated proof of
split eligibility or a replacement for parent source-pin inspection.

```sh
python re/automation/Acceptance/SketchCorrelation/Run.py \
  --plan /private/AdmittedDiscoveryPlan.json --output /private/NewComparison.json
```

Use Python 3.14 and unused outputs. The native receipt field named
`exact_application_build` reports API revision `34.4.1`; installed build
`34.4.1.1011` is independently admitted by the parent.

Each input runs in a fresh pinned offline decoder process. `ArchiveWorker.py`
reuses the existing source-fingerprint verifier, validates imported module roots,
and observes typed `BindLineLoop` arguments without altering the parser. Raw nodes
stay inside local process pipes. The report emits only structural counts,
digests, comparison booleans and fixed diagnostic text. It omits names, IDs,
coordinates, scalar values, private paths and persistent references. A malformed
or mismatched receipt refuses without publishing; output reuse also refuses.

Comparison uses API owner labels for observation consistency, not as proven
archive or cross-save ownership. Relation operands absent from the local roster
remain unresolved. Equal numeric pairs are candidates only. The stored-member
pair diagnostic uses `f08`/`f0c` and never substitutes list position or geometry.
The traced archive sketches cover the promotion arguments, not every archive
object. Zero candidates does not prove that no individual correspondence exists.

Successful exit means the diagnostic was recorded. `qualified_links` remains zero,
`native_to_archive_bijection` and `portable_complete` remain false, and native
conversion acceptance remains `not_established`. Parameter/flag/region semantics
and authored/derived classification retain their unresolved status.

Process checks in `tests/Research/SketchPromotion/IdentityCorrelationTests.py`
execute this CLI and the real offline decoder with independently authored receipt
fixtures. They cover privacy, unresolved operands, no promotion, output reuse,
held-out declaration refusal and changed proof binding. They run through the
existing full-suite planner, shards and completeness report; fixtures do not
claim native host health. Current-head CI, actual configured approval and native
merge-group acceptance remain separate requirements.
