# Planning input hashes follow committed bytes

## Expectation

Planning views regenerated in a clean Windows checkout match the trusted generator reconstruction from Git objects.

## Actual behavior

A checkout can expose CRLF input bytes while Git stores normalized LF bytes. The planning builder hashes the working files as bytes, so a local build and its freshness check can both pass while the generated manifest differs from a trusted reconstruction using committed input blobs. This affected the combined planning register and links during PR #600 integration.

## Workaround

Materialize the exact committed input bytes in the task-owned checkout, regenerate and check the views, then compare the manifest hashes and trusted reconstruction against the proposed Git tree. Preserve the existing Git configuration and do not edit generated views by hand. Recheck after each input change.
