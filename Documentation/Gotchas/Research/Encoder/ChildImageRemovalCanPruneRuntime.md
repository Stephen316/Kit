# Child-image removal can prune a pinned runtime parent

## Expectation

Removing a temporary qualification source image can appear to leave its pinned runtime parent intact.

## Actual behavior

Docker image removal also prunes untagged parent images by default.
The first prepared-input probe completed source-image execution, then cleanup removed its untagged runtime parent.
The second probe could no longer create a preparation container from the recorded runtime ID.
Image inspection confirmed that the runtime ID no longer existed.
No complete two-case qualification result was published.

## Workaround

Remove the exact temporary image with `docker image rm --no-prune`.
Preserve the pinned runtime and every other parent image.
If a task-owned runtime is absent, rebuild it from the same locked inputs and record its actual new image ID.
