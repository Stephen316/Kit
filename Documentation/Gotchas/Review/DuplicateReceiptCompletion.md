# Duplicate dispatches must preserve completed native results

The account runtime could correctly skip a handled comment, while its completion job interpreted the absent new publication as a failure.
That path could replace an existing result with a failed check and confused reaction.

The review job now distinguishes successful receipt reuse from new publication.
Completion skips failure reporting for reused receipts and derives the reaction from the registered native review.
A failed receipt without a corresponding review retains a confused outcome.
New account execution still requires an unexpired request, but a queued duplicate can reuse its existing receipt after expiry.

This repair is linked to the review of revision `689bd574eef0bf4a770b30a8d41110b2ebea684a` in PR 410.
Live duplicate-delivery acceptance remains pending protected default-branch rollout.
