# Rounded metric move coordinate binding

Scope: A08c-MoveBodyDecode, positive-X controls from the independently qualified 2026 move-body corpus.
Confidence: confirmed readback for the bounded archived coordinate; wider move, copy and rotation grammar remains unqualified.
No new byte framing rule or serializer layout is introduced.
The change reuses existing named scalar parsing and feature-record containment.

## Recorded evidence

- Source archive: `move-body-solidworks-edit-dx_mm-13.125.SLDPRT`.
- SHA-256: `909206f85dfab2a01eb5ac173c45da5038b4ac39562c5a6847efdf9fa31ce726`.
- Source catalogue SHA-256: `b92402c47c3b75095f976abf04811760170030188b08197d8a5bd91039441734`.
- Independent native audit SHA-256: `fe9e0482d6b711cdd484ed5335a41d5bfdd7b6c2713fa41b0551593add8bc694`.
- Saved display metadata: millimetres, decimal mode, two decimal places.
- Feature owner: native object 39, `RecipeFeature`, `Body-Move/Copy`.
- Existing typed D1 scalar: name offset 17368, value offset 17400, value 0.013125 m, scalar object 35, role `native`.
- XML display: `13.13`; independent saved and fresh-reopen native coordinate: 13.125 mm.

The original exact-value gate compared 0.013125 to 0.01313 and refused the scalar.
This is a binding failure, not missing native scalar bytes.
The new rule uses the matching feature name/record and exactly one named coordinate scalar, then corroborates it with the known decimal display precision.
It follows the existing decimal rounding convention used by the paired sketch-length reader.
It never searches for a fitted coordinate value or uses an absolute file offset in production.

## Deterministic replay

The existing catalogue-replay tool retained the original capture/native-report bindings and decoded all 16 archives twice.
Elapsed: 25.631 seconds. Replay SHA-256: `4c5820ecdecf995b0c9856f875a6b3106948c06e69d23786f71013d82ecd7a3f`.
Only the rounded edit changed; the other 15 neutral documents remained byte-identical.
The edited move is typed with translation `[13.125, 0, 0]` mm and D1's exact eight-byte scalar provenance.
Unresolved records changed from 930 to 928; all 16 statuses remain unresolved.
The other five reason counts and all original receipts remain unchanged.

The native-only and retained-byte groups still contain 416 and 432 entries respectively.
The unnamed Exploded Views folder comparison, part property diagnostic, seed direction/frame comparison, complete source inventory and SDK native acceptance remain open.
Private CAD binaries were not staged. Existing native captures were not regenerated.

[Grouped evidence](../../automation/Acceptance/MoveBodyDecode/EvidenceGroups.json) is produced by `GroupFindings.py` using pinned replay/case hashes.
