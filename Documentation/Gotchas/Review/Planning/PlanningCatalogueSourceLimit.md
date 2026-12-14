# Planning catalogue growth can invalidate a review fixture

## Expectation

A generated-review fixture based on real catalogue inputs should exercise exact reconstruction within the existing context budget.

## Actual behavior

PR #507 increased committed `Documentation/Planning/Links.json` to 160152 bytes.
The review collector correctly refused it under the 160000-byte per-source limit.
The fixture expected complete input before applying its budget pressure and failed before that behavior ran.
The total 900000-byte context budget was not the cause.
[Failed process job](https://github.com/TryUniCAD/Kit/actions/runs/47551269972/job/145771281138)

## Workaround

Build an isolated compact baseline with identical decoded JSON data and regenerate its outputs with the trusted builder.
Keep an explicit oversized-input process case that requires incomplete coverage and refuses generated receipts.
Preserve the production source limit, encoded-context budget, and complete-input requirements.
The fixture compaction does not make an oversized production input reviewable.
