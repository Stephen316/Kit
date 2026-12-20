# Retain exact scalar source history

Run registry qualification with its existing single owner. Keep
`ScalarExposure.sqlite3` and `ScalarExposure.json` together under the same
registry output root. The database holds digests for exclusion only. The
checkpoint verifies the retained prefix before subsequent publication.
A missing database or an older copy that disagrees with the checkpoint
blocks publication. Restore the matching evidence before retrying.

Before learning, the owner records archive hashes and uses a private snapshot
for the selected files in each recipe. The repair reader uses the same
snapshot format. Cache hits and new results both recheck on-disk input
hashes. The memory cost scales with the selected files in one recipe.

At drain the owner includes previous content-addressed catalogues, active
and retired role receipts, native file rosters and retained part files
without a final receipt. Temporary SOLIDWORKS lock files are excluded.
The scan is confined to this output root. Previously deleted evidence,
other campaigns and byte-distinct resaves can remain unknown. Keep old
profiles pinned for resume. Old profiles retain their original exclusions.

A two-process restart with a simulated preflight hold preserved 28 of 28
digests with the same rule. A separate import increased 1,266 exclusions
to 1,301, including 28 verified void-batch files and four previously missed
sources. Missing and rolled-back databases were refused. Five recipes
retained their earlier results apart from traceback locations on cold
and warm replay. Repair replay agreed on all five statuses. These checks
establish offline behavior only.

New catalogues bind the ledger checkpoint. The working reader holds scalar
projection if publication is interrupted or a pinned generation is behind
the registry ledger. Resume still checks the original input and reader pins.
A read-only g2 import found 2,353 distinct hashes, including a retained
baseline that lacked a final receipt. This is a conservative exclusion list.
It cannot attest to the completeness of evidence deleted before import.
