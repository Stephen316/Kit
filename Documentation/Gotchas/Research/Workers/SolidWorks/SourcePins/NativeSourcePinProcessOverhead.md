# Native source pin process overhead

Native source preparation must compare every working-tree source byte with its
pinned commit. On Windows, launching a separate Git process for each source can
make repeated preparation exceed the enclosing process timeout. Read the pinned
objects in one Git batch, parse each binary object by its declared length, and
retain every per-file comparison and source-path check. This avoids caching source
results across preparations.

The combined sketch process check timed out at 120 seconds before this change.
The post-change process result is recorded in the consolidation PR.
