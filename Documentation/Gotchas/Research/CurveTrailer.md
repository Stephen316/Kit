# A valid configuration record can hide a wrong curve boundary

The 34 disclosed projection saves in the [wire replay](../../Changes/Research/WireRoster.md) end with 16 zero bytes after the second frame. Counting feature body callbacks leaves an apparent missing root. Count actual top-level reads instead. Slot 10 is a two-byte reference to an existing `moEnvFolder_c` and does not open a body. The last counted root is the reference curve.

At reader `2db4199026dc3`, both `model_is_part` and `cmgr_f658` were 1. After the last root, `ReadResolvedMut` calls `ReadMbsMut`. Its `moPartConfiguration_c.SerializeMBSMDataObjects` schema reads a 32-bit array count followed by signed keys and object pointers. The graph reader requires exact stream exhaustion.

An offline experiment bypassed the unresolved curve body in memory, testing each of the 17 possible handoffs from the second frame end through stream end. Only a 12-byte skip beyond the frame allowed the remaining four bytes to parse as an empty array in each original. Truncation by one byte, extension by one byte and a count of one without a row failed at that handoff. Changing all 12 skipped bytes left the result unchanged.

A counterexample preserved total length and replaced the final ten bytes with little-endian count 1, key 27 and a null pointer. All 34 altered streams admitted two handoffs. Six bytes past the frame yielded one entry. Twelve bytes past the frame still yielded an empty array. These were synthetic parser controls with the body skipped and its allocations unknown. Neither handoff proves a vendor-valid document.

Do not infer a fixed four-byte footer by scanning backward. Require a forward curve body walk and verified allocation sequence. A projected curve followed by an independently typed feature would distinguish the curve end from the configuration record. The [wire tail](WireTail.md) remains unread.
