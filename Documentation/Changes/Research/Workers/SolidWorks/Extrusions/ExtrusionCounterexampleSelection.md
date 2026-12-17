# Retained extrusion counterexample selection

`SelectCounterexamples` scans training-owned native saves for the same
SOLIDWORKS build, extrusion owner shape, and observed schema. It ranks
cases by rejected dimension bindings, then by fields that gain measured
variation. The retained capture identity breaks ties.

Pass the initial recipe comparisons, models, and excluded evidence tokens.
The caller uses `TrainingTokens` to admit evidence whose ledger claims
all have the training role. Supply prior challenge tokens in
`excluded_tokens`. Preserve the returned `examined_tokens` and exclude
them from independent challenges, even when the selector skips a case
after ranking.

Use the returned `training` observations to refit held hypotheses. The
selection trace records the before and after alternatives and the tokens
for each adopted case. An unchanged `no_progress` receipt lets the caller
skip scanning again. The caller must verify the prior receipt and reader
revision before reuse. This step performs offline discovery only.
Independent native verification and publication remain pending.

## Retained process evidence

Python 3.14.6 replayed run `20261217-204219-986514` at selector revision
`4062040ef08c78b9778131945edcc2d307aac406` and reader revision
`9a69314af94f9a928fee8829eb5d3a48f636e751`. The unmodified seed returned
`no_progress` and its repeat returned `unchanged_no_progress`.

A separate replay limited the midplane seed to seven native saves with
unchanged depth. No binding fit that seed. Excluding all 45 original
challenge archive hashes, the selector chose one distinct 25-token
native case. Its depth variation let the refit bind `depth1_m` to
`D1`. The evidence identity was
`05d67b491d3b8b61fb7b258da2518900ad4cb1a0866779e866f0a3530d61cd70`.
The original challenge batch hash was
`b2b75d9bf6d0ecb44bd78cd4e625467657d09a45ea93dfbe84f7e17dd62bc381`.
No additional native captures ran.

See the [earlier dimension learning](ExtrusionDimensionLearning.md) and
the [exposure metadata limit](../../../../../Gotchas/Research/Workers/SolidWorks/Extrusions/ExposureDigestLimit.md).
