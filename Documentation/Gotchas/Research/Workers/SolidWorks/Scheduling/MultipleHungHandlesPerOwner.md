# Multiple hung handles on one process

A synthetic Windows process with a single explicitly created probe window returned two hung handles in the catalogue process check. A receipt per handle therefore duplicated its owner in the sibling blocker list.

Track continuity by handle. When several handles on the same process qualify, record the handle with the longest registration overlap once for that process and creation time.
