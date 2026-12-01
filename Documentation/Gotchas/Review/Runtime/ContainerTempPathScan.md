# Bandit flags container paths under /tmp

A `/tmp` path passed to `docker run` names a directory inside the container, so it might seem safe from host temporary-file attacks.
Bandit `B108` matches any string literal that starts with `/tmp`, `/var/tmp` or `/dev/shm`, including container arguments.
It flagged the review runtime's `--tmpfs /tmp` and `--workdir /tmp` arguments and failed every merge-queue candidate.

Mount the container's private tmpfs at a dedicated path such as `/review` and point `HOME` and `TMPDIR` at it.
Do not add the rule to the skip list or an inline `nosec` marker.
See [the repair](../../../Changes/Review/Runtime/ReviewRuntimeScanFindings.md).
