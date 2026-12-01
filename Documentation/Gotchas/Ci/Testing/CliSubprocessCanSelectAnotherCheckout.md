# CLI subprocesses can select another checkout

A test can import the intended SDK and still launch a different CLI revision.
The child process inherits `PYTHONPATH`, but resolves each relative entry from
its own working directory.

The linked-reader verification used `PYTHONPATH=src;Cli` with a pinned Python
environment installed from another checkout. The CLI helper changed its working
directory to a temporary output folder. Neither relative source directory existed
there, so Python selected the older editable installation under
`C:/Users/jdhar/Desktop/Kit-main`. In-process D19 reads passed while its CLI child
returned the older sketch projection. Other CLI children did not recognize the
new preparation and publication commands.

The independent process-identity audit reproduced both origins. Absolute source
paths selected the intended D: worktree from the same temporary folder and with
the same interpreter. Its digest is
`966540da4cff51c7652e58057b26c4f6b26039d2a9fbe30fe9d018d1119feec5`.

Use absolute checkout paths for both `src` and `Cli` before subprocess launch
when verifying a checkout with a shared interpreter. Check the actual imported
module origin. A claimed installed-package test instead needs an installation
bound to that exact revision. Preserve a mistaken-origin result as an environment
failure; it does not prove a regression or acceptance in the intended revision.

The [verification record](../../../../re/automation/Acceptance/ReaderWriterSwarm20261201/CompatibilityLinkedReaders.json)
retains the original failures and the corrected source-bound results.
