# Interrupted investigator source checkout

A linked worktree can exist at the expected Git revision while Git is still materializing its tracked files. A process exit at that point can leave an incomplete worktree without a checkout receipt. An earlier exit can leave a branch before Git registers its worktree.

Resume through the investigator's matching source preparation journal. It validates the repository, branch and revision, checks for edits, and completes sparse preparation using a private per-attempt worktree and index. After that step the investigator materializes missing files in the canonical worktree. Preserve older incomplete worktrees that lack the journal for local inspection.

When the originating worktree is sparse, Git may copy its patterns into the new linked worktree. The investigator verifies and pins those inherited patterns before changing the linked worktree's configuration.

The source preparation process regression interrupts a supervised worker while its Git smudge filter is blocked and verifies recovery on the next attempt.
