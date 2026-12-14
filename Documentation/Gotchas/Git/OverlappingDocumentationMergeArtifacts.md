# Overlapping documentation merges can retain contradictory fragments

## Expectation

A clean automatic merge preserves one coherent description of accepted CI policy.

## Actual behavior

The research consolidation inserted older target-base selector and pre-activation fragments into the accepted CodeQL change record. Git reported no merge conflict, but the result contained broken sentences and contradicted the recorded activation and selector policy.

## Workaround

Compare the complete merged document with the accepted base and each source claim. When the added fragments only duplicate outdated wording, restore the accepted document exactly and retain source history in the merge ancestry. Verify that no workflow, selector, security gate or activation state changes as part of this documentation repair.
