# Promisor fetch can reject a tracked checkout blob

During the [shared reader and writer delivery](https://github.com/TryUniCAD/Kit/pull/437), Git stopped a sparse partial worktree merge before creating `MERGE_HEAD`. The lazy fetch reported `not our ref` for another object while requesting the new base's `AGENTS.md` blob. The base commit and tree were available, and the tree named the requested blob.

Confirm the path and blob ID in the exact target tree. Fetch only that object with `git -c fetch.negotiationAlgorithm=noop fetch --no-tags --no-write-fetch-head origin <blob>`. Verify that the object is now available locally and retry the original operation. The targeted fetch restored the tracked blob in this case. It did not change the sparse patterns or require a full checkout.
