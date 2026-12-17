# Integer arrays store a separate growth word

A counted integer array can appear to have a 64-bit count when its second header word is zero.
That interpretation passes the retained mirror controls but describes the format incorrectly.

The exact-build `suUIntArray::Serialize` reads two signed 32-bit words: element count and allocation growth.
It then reads `count` unsigned 32-bit elements.
The growth word is not part of the count.

Read both words separately.
Use only the first word for element traversal.
Keep the second word as allocation metadata.

The mirror research reader uses this rule for the matrix-index helper.
[Loader findings](../../../../../../re/solidworks/records/RetainedMirrorBodyDecoder.md) bind the module hash and serializer address.
[Retained verification](../../../../../../re/automation/Acceptance/RetainedMirrorBody/Retained.json) records the independent archive comparisons.
