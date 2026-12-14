# Validate a loader before persisting its upgrade

## Expectation

A rejected optional capability should leave the existing campaign configuration usable.

## Observed behavior

Persisting an upgraded manifest before constructing the loader can record an invalid descriptor permanently.
Subsequent correction then appears to replace an already admitted loader.

## Required order

Validate adapter source, binding structure, local paths, executable identities and receipt-key shape before changing campaign state.
Require the exact descriptor digest for initial admission during a checked controller upgrade.
Retain the prior manifest and status only after validation succeeds.

The investigator CLI process regression checks rejection without manifest, status or charge changes.
The [change entry](../../../Changes/Research/Investigator/AuthenticatedLoaderQueries.md) records the configuration contract.
