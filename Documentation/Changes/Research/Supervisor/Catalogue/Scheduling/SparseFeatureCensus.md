# Sparse feature census

The dispatcher checks out the pinned capture tools and their parent files for
the feature census. Repair and integration checkouts retain their full inputs.
Git worktree creation and removal have a separate 30 minute timeout. Other Git
commands retain their three minute limit. No dispatcher options changed.

CoverageCensus ran against the installed API reference and revision 46e6417865.
It returned 13 family tickets for 109 uncovered types and left its temporary
parent empty. This measures discovery only. No recipe was promoted.
