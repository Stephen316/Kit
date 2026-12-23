# Future blind extrusion capture request

Status: proposed, inactive, not authorized. No v3 implementation has been frozen.
First resolve the relation-body and typed first-operation holds. Do not run this
as validation of an unfrozen or repaired implementation.

`BlindCaptureCases.json` is the ordered pair of existing P03 case objects for
`ValidateSolid` and the supervised `ProgressCapture` request's `case` field.
For each case the operator must supply the current owner-approved guard
`snapshot` and a bounded `discriminator`, pass admission and independent
fresh-process verification, and verify the cases are new and do not overlap
any reserved or retired source. The zero snapshot used in the offline shape
check is not an authorization. Do not bypass a duplicate, resource, guard or
lineage refusal. Each capture normally produces additional edits and variants;
keep them sealed and record the complete roster rather than silently assigning
them to validation. A direct P03 request with `direction: -1` is refused
by the reviewed request options; use the existing `direction-negative` output
variant, not an altered request or a bypass.

1. Capture case 0: 43.7 by 26.3 mm rectangle on XY, single blind forward
   boss, 13.1 mm depth. Keep baseline A as the control; independently reopen
   and measure it, saving source and measurement hashes.
2. Capture case 1: identical rectangle, 14.41 mm depth, and select its existing
   `direction-negative` variant as the reversed challenge. This is a separately
   authored model at the changed depth, not an edit of the first control file.
   Seal challenge bytes and measurements until the implementation, hypotheses,
   comparison procedure and disjoint roster have been frozen and hashed.
3. After the challenge, independently reopen the **same** control source from
   step 1, remeasure it and compare the before/after controls. If the supervised
   path cannot schedule that reopen, the bracket is held; do not replace it
   with an unrelated baseline or claim the existing initial reopen was after
   the challenge.

For every reopen record the application version, source and sidecar hashes,
open/save diagnostics, native feature types and order, first-operation state,
body count, sketch origin and world frame, support plane, reverse flag, end
condition, depth, volume and centroid. Compare the frozen candidate and the
wrong-reverse hypothesis, and preserve mismatches as counterexamples. A held
candidate, unsupported frame, changed control or failed measurement is not a
pass. This checks only the stated single-blind scope; it does not establish
native acceptance, authoring breadth or production support.

The exact values and order are also in `BlindCaptureRequest.json`. Case-shape
acceptance is not guard admission, an available desktop owner, a successful
capture, or evidence that these values have never been used; those checks must
be made by the operator against the live reservation and source rosters.

The current generic P03 readback records the feature type, reverse and end
flags, history and body count, but does **not** expose a native `create` versus
`join` first-operation measurement. An independently reviewed measurement path
for that distinction is another prerequisite; do not treat a boss type or merge
flag alone as that proof. If it is unavailable, hold the base-operation check.
