# Measured feature progress

Use the [retained readback command](../../../../Tasks/ResearchCommandLine.md#compare-retained-solidworks-reopens)
with `--require-inventory` to compare each decoded archive with its own
independent SOLIDWORKS reopen. Exit 3 preserves the differences when fields,
timeline membership, unambiguous ownership, row order or stored row numbers fail. Without this
option the exit status still covers the selected modeling fields alone.

Inspect `feature_progress` by catalogue identity. The report counts distinct
archive hashes separately from observations. It separates missing and extra
row types, failed measured fields, opaque metadata, opaque modeling records
and retained bytes by document section. Use `next_action` to route work to
the reader before scheduling another capture. A measured inventory match
covers the selected fields and ordered tree only. The original findings
remain visible. No board completion, native acceptance, byte accounting or
conversion qualification follows from this result.

## Evidence

Verifier `7033e51dc1702d7071be5613796211c8c65f307a` with reader
`d58f4b5e9d827b35ce3d7efa615a78d64e1f2915` matched all 640 Run32
circle inventories. All 152 Run31 boss archives matched the selected fields,
but each had one extra exploded views folder. With the new exit option,
verifier `0d857f80f051900a37f9c37b4c2cc327dcc5e4db` returned 3 on five
Run32 files with reader `b5513844` and 0 on the same files with reader
`d58f4b5e9`. Both readers passed the original modeling checks.

A second control exposed a gap between the displayed order and stored
row numbers. After filtering the empty manager, the last two boss rows
still carried their previous numbers. The stricter check compares each
stored ordinal to the independently enumerated position as well.
