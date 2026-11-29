# An empty branch ref blocks unrelated fetches

A fetch of a valid remote branch normally works independently of other local branch names.
An empty `refs/heads/t3/48e459d1` file instead caused Git to reject the shared object traversal.
The error was `fatal: bad object refs/heads/t3/48e459d1`.

Preserve unexplained shared metadata. Use an independent clone for the repair.
The independent clone fetched the same remote head and main successfully.
No existing ref or worktree was removed or rewritten.
