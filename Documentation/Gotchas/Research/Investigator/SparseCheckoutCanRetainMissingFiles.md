# Sparse checkout can retain missing files

Expected: successful startup means every required proposal source file was materialized.

Observed: an initial proposal checkout reported a long filename under an `Acceptance` asset subtree.
The earlier controller subsequently completed read-only decisions.
Checking a later Git command alone does not prove that an existing partial worktree is usable.
The Windows process reproduction measured sparse-checkout exit 0 with a long-path error and a later checkout exit of 128.
The existing helper rejects nonzero exits; the missing boundary was validation when reusing an existing directory.
The original campaign's complete command status sequence remains unverified.

New investigator worktrees exclude broker-denied asset subtrees and use command-scoped long-path support.
Startup checks non-sparse index entries and refuses missing files before reserving a model call.
Keep existing worktrees and data intact for inspection.
Do not use a global Git configuration change or ignore failed command exits.

Git documents [non-cone exclusion patterns](https://git-scm.com/docs/git-sparse-checkout.html).
Git for Windows documents [long-path opt-in](https://gitforwindows.org/git-cannot-create-a-file-or-directory-with-a-long-path.html).
See [checkout behavior](../../../Changes/Research/Investigator/DurableInvestigatorProgress.md#checkout-materialization).
