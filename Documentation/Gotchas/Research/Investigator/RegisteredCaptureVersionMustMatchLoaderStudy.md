# Match the loader study to the capture application

## Expectation

An authenticated installed loader might appear sufficient for investigating the current native captures.

## Observed behavior

Two SOLIDWORKS releases are installed. The initial local capability proof used build 33.0.0.5050.
The registered `SldWorks.Application` capture route uses build 34.4.1.1011.
A valid signature and target hash establish the selected file's identity, not its relevance to another release.

## Required boundary

Resolve the capture harness's application registration and verify its executable and relevant module identities locally.
Retain signing status, version and SHA-256 without publishing private installation paths.
Create new immutable bindings for the intended release. Preserve the earlier proof as a separate capability demonstration.
Do not transplant procedure addresses or field layouts across module hashes.

The current model-module hash matches the authored modern serializer research.
That match permits evidence reuse with its original limits; it does not prove a field rule for an unresolved capture.
