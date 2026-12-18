# Feature rectangle face-owner learning

Automatic P03/P04 rectangle learning now checks a measured face-owner receipt
against each P04 sketch's typed historical selection. Training-only preflight
binds the archive and checkpoint to the retained case, and the observation
checks the exact native build. A measured owner must match the unique healthy
native feature and the typed boss; malformed or contradictory measurements stop
the candidate. Missing and held receipts retain `not_established`. A matched
receipt is labeled `matched_source_receipt` for that training observation;
source-only projections remain provisional and do not inherit that status.

The sketch-specific native measurement now invokes the same optional owner
collector as the catalogue program measurement. Existing fields and old
receipts remain compatible. See [the receipt description](../Sketches/SketchFaceOwnerReceipt.md).

Offline verification froze the full retained candidate with 44 P04 face
observations still unverified, because their existing receipts lack this field.
An observation-boundary smoke using simulated additive receipts checked matching,
contradictory and wrong-build cases. The full catalogue sources compiled against
the installed interop assembly without launching SOLIDWORKS. No new native
owner measurement or independent validation was made.
