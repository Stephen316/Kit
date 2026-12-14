# Loader receipts need independent host verification

## Expectation

A successful provider process could appear sufficient to expose its results to an investigator.

## Observed behavior

The provider envelope alone does not bind a result to the host's approved target, adapter or retained artifacts.
An old shared snapshot can also change after a later query.
The local capability therefore retains a separate immutable snapshot for every signed receipt.

## Required boundary

Pin the adapter revision and exact private binding digest in the operator profile.
Verify the receipt signature, query, target identity, tool versions and residual unknowns in the trusted host.
Independently hash the retained raw result and immutable per-query snapshot before returning a sanitized payload.
Refuse changed artifacts and stale source. Preserve diagnostic files locally.

The [implementation entry](../../../Changes/Research/Investigator/AuthenticatedLoaderQueries.md) records usage and verification limits.
