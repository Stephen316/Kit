# Review execution deadline

## Behavior and configuration

The trusted `AccountReview.ExecutionSeconds` setting controls the complete model
execution deadline, including continuation attempts. Its default is 300 seconds;
this deployment selects 600 seconds. Only integers from 1 through 1800 are valid.
The existing 300-second review target remains a reporting target.

Credential token acquisition and persistence each have a separate two-minute
limit. Failed or cancelled admitted reviews recover their input artifact even
when job outputs are lost. Failures publish a native check and a deduplicated
comment; unavailable input produces a comment after reauthorizing the original
mention, without claiming a reviewed revision or issuing approval.
Input preparation that selects a request but rejects its bundle also invokes
failure publication, even when the preparation job returns successfully. Its
original failed input check remains available with the rejection reason.

The 120-cent per-review hard limit and 4000-cent daily limit remain independent.
Longer execution does not authorize additional spending, omitted source coverage,
automatic approval, or bypassing any CI or queue gate.

## Evidence and limits

Run [46612872261](https://github.com/TryUniCAD/Kit/actions/runs/46612872261)
failed at the hardcoded 300-second deadline while reporting $0.496909200 usage
against its $1.20 allowance. These counters were incomplete at termination, so
they are not a final settled cost. A longer deadline addresses that premature
time stop; it does not guarantee completion under the separate spending cap.

Static checks, current-head review and native queue process coverage must be
recorded before delivery. The adaptive scoped path remains in PR #432.
