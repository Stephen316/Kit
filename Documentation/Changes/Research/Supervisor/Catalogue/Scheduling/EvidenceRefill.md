# Bounded catalogue refill

[Retained-first admission](RetainedFirst.md) supersedes the original case-only selection below.

The original SOLIDWORKS research guard could select unused cases from the existing
three-value recipe grids. It tries qualification, discovery and holdout in
that order, keeps the P05 and cut-revolve exclusions, and round-trips each
selection through the catalogue validator. Each cohort uses one mode and at
most 128 cases. It stops when the legal grid is exhausted.

Run the following with the guard interpreter from
`re/automation/InferenceGrid/Authoring` using a local trusted checkout,
a share-safe copy of the guard status and the original queue selection.

```text
python -B CheckEvidenceRefill.py ROOT SNAPSHOT QUEUE_SELECTION
python -B PrepareRefillGuard.py ORIGINAL_GUARD NEW_CANDIDATE
```

The check invokes the pinned catalogue command in temporary directories
with preparation only. The second command produces an exclusive new file
for the exact supported guard hash. It does not install or start anything.
Preserve the previous guard, owner, sealed plans, recovery policy and stop
markers. Install only after a settled checkpoint and an idle native host.

Plan hashes are checked before using history. Reserved and previously planned
identities are excluded across revisions. Within the selected source revision,
two different cases with the same native rejection hold that recipe if there
is no successful native counterexample. An unresolved decode establishes only
that the case got past capture. A changed revision requires a fresh assessment.
The report is local scheduling evidence and cannot qualify a decoder.

## Verification

With catalogue revision `3d6f8f40a9668cae963b901f21a0d6f6f3556509` and
the retained history through run 35, the catalogue materialized 27 qualification,
62 discovery and 20 holdout cases. All 109 identities matched, with no
duplicates. The next selection was empty. The controller registered 11 capture
batches and 109 dependent decode jobs with zero attempts in the isolated
preparation stores. The selector held thin revolve for 354 distinct native
body measurement rejections. This proves admission behavior only.

See the [refill gotcha](../../../../../Gotchas/Research/Supervisor/CaptureGuard/UnboundedRecipeOffsets.md).
