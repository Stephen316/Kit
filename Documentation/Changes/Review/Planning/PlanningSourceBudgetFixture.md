# Planning reconstruction fixture preserves source limits

The generated-review process fixture now creates a compact baseline from the real planning catalogue.
Its decoded JSON data remains identical to the checkout source.
Both fixture revisions retain exact generated outputs from the trusted planning builder.
The fixture writes isolated Git objects and a temporary index without publishing refs or changing checkout files.

This separates successful generated reconstruction from the independent large-source refusal path.
The process coverage also submits an oversized changed planning input and requires incomplete coverage without generated receipts.
The production limits remain 160000 bytes per source and 900000 bytes per encoded review context.
No reviewer, approval, reconstruction, or budget rule changes.

## Verification

The original PR process job failed because committed `Links.json` measured 160152 bytes.
The collector correctly omitted that source and rejected generated reconstruction with incomplete input.
[Failed job](https://github.com/TryUniCAD/Kit/actions/runs/47551269972/job/145771281138)

The corrected fixture is included in the existing reviewer process compatibility job and complete merge-queue suite.
Current-revision remote execution and configured review remain pending at publication.
See the [source-limit gotcha](../../../Gotchas/Review/Planning/PlanningCatalogueSourceLimit.md).
