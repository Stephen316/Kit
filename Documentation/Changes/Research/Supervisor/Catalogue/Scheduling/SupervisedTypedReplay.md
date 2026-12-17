# Supervised typed offset comparison

Run SuperviseResearch.py with the existing retained replay configuration,
`registry` and `retained_replay` enabled, and an optional `typed_offset`
object. Its `reader` must be the absolute path to the clean SDK checkout
and `revision` the full Git SHA. Keep the existing learned reader pinned.
Omit the object to retain the original registry selection. Use a fresh
output directory when changing the configuration or either pin.

The supervisor passes the second reader to DecodeRegistry.py, binds it to
the replay identity, checks the complete roster on recovery and executes
typed comparisons in their own process. It never requests typed-only mode.
A missing revision or a changed checkout fails before a replay attempt.

## Process evidence

The supervisor replay worker at `a19e787bce9df47a17ca4e06e6acd643a6033441` with the original reader
`4a5b2156bb94a93b696080f55a1436f877cd62a3` and the typed reader `e6f0959f93286507dbe687a89ccab652448fb58b`
drained 2,698 rule and case comparisons, 18,081 projections and 29,545
field checks. No recipes in this retained roster were unsupported.
The 2,640 original and 58 typed results each matched their separate run
by rule key and source. The typed portion covered 580 saves and 1,740 fields.
The supervisor reopened the completed receipts and reported drained.
Missing and incorrect revision probes both refused launch. The original
configuration still selected 24 plans and 2,640 comparisons.

Progress.json SHA-256 is `8fba450f3f73f583dd83e69674da01b0778877317da495291cf2706bebba2905`.

These offline comparisons do not resolve the general switch learner,
release Run37, qualify additional frozen rules or establish native conversion.
