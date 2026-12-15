# Retain a snapshot for each accepted query

## Expectation

A receipt with a snapshot digest should preserve the exact bytes that the digest identifies.

## Actual behavior

The adapter's first implementation hashed its shared working snapshot.
A later query updated that file.
The earlier receipt still authenticated its raw result, but its exact snapshot bytes were no longer retained beside it.
Source review identified this gap before final handoff.

## Workaround

Retain `Snapshot.local.json` inside each query directory before signing the receipt.
Use the shared snapshot only for the next invocation.
The process acceptance driver verifies the first retained snapshot again after a real follow-up query.
See the [source-bound proof](../../../../re/automation/Acceptance/LocalLoaderEvidence/CapabilityProof.json).
