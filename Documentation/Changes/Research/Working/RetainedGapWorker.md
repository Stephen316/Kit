# Offline retained-control gap worker

`RetainedWorker.py` runs a `retained_controls` decision from the pinned gap
selection. It verifies each selected archive against the selected role hashes
and the capture receipt. The receipt itself must match the file in the
selection's source Git revision, independently of the control folder. The
measurement hash, archive set and reader checkout are checked again after the
comparison. The ranking's reader revision must match the configured revision.

The worker uses `WorkingFiles.Run` to read every selected archive with the
configured reader. Only strict reads without reader errors are admitted. The
existing `RetainedExtrusion` comparison then checks P03 or P04 against the
retained measurements. It writes the comparison and fresh neutral reads under
an absolute output directory, in a separate directory for each gap identity.
A supported comparison yields `completed`; a contradiction yields `rejected`;
an ambiguous or unsupported comparison, missing or changed input, or reader
failure yields `waiting_evidence`. The controller's receipt, not an output
file alone, remains authoritative. The result binds the comparison,
capture receipt, measurements, stock and selected archives, neutral documents,
and reader receipts as evidence, so later changes invalidate completion.

Configure a trusted `GapProgress.py` worker argv, for example:

```json
{
  "retained_controls": [
    "/tmp/py314/bin/python", "-B", "/repo/re/automation/InferenceGrid/Authoring/Independent/RetainedWorker.py",
    "--reader-root", "/tmp/reader753",
    "--reader-revision", "1a79a30326a9d241f4a913b9d3ac23ccf77114a8",
    "--output", "/research/retained-evidence"
  ]
}
```

The reader root and revision, output and optional `--controls-root` must be
absolute. The optional control root permits a separately maintained copy of
the selected relative capture paths; its receipt must still match the
selection's source Git revision. Give the output, controller store, checkout
and configuration a private trusted owner. Preserve them across wakes. No
capture, model provider, native CAD process, publication, or native acceptance
is authorized by this worker. The controls were disclosed and used to develop
the comparison: success is not blind validation or general rule qualification.

An interrupted attempt is held rather than automatically repeated. Inspect its
controller receipt and partial output before taking action. There is no resume
of the same identity in this controller: a genuinely changed selection or
ranking, such as one produced after the reader or evidence changes, creates a
new identity. Do not reset the ledger just to evade its one-attempt guard.

## Process verification

The companion `CheckRetainedWorker.py` drives real controller and reader
processes against an existing selection. It has `sequence`, `interrupt`, and
`tamper` scenarios, or `all`; use a new absolute output directory. `interrupt`
kills the wake while the real worker is reading, then checks recovery, the
other decision and the no-repeat guard. `tamper` changes a copied archive, not
the retained original. The checks do not establish native CAD acceptance.

On Linux, a fresh `RankGaps.py --run /tmp/full` selection at source revision
`91fb1e13de0e37915e9b3354c5d7af74835f73e1` ranked 110 parts, 65 designs and
205 decisions, with no unavailable parts. The following real-process check used
reader revision `1a79a30326a9d241f4a913b9d3ac23ccf77114a8`:

```sh
/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckRetainedWorker.py \
  --selection /tmp/retworker-selection/Selection.json --ranking /tmp/retworker-selection/Ranking.json \
  --reader-root /tmp/reader753 --reader-revision 1a79a30326a9d241f4a913b9d3ac23ccf77114a8 \
  --output /tmp/retworker-check-v1 --scenario all
```

The first two wakes completed P03 (8 controls) and P04 (11 controls), then
reported no eligible offline action and a need for evidence, a worker or an
owner. Changing a copied P03 archive after settlement invalidated its
completion. This evidence is restricted to the disclosed controls and does
not claim publication, blind validation, a vendor rebuild or native acceptance.
The interruption check killed the controller during the P03 read, held P03
with one attempt, and completed P04 on restart without retrying P03. A separate
tampered control copy was held with no successful result. Ambiguous,
contradicted and unsupported comparator outcomes were not observed in this run.
