# Nested plane inputs in projection replay

Run the [working relationship comparison](WorkingRelationships.md) on a fresh output directory with a pinned reader. For projected sketches, inspect the nested plane edges and the neutral replay separately. The strict document remains unchanged.

For completed reference planes in the resolved stream, the comparison follows the local plane reference in `moRefPlane_c.f6f8.moFaceRefPlnData_c.f90.f58`. The reference must lie inside the owner, point into the same configuration and resolve by native ID to one preceding plane. The replay distinguishes the direct parent from the root of the chain. It checks the timeline type, order, provenance and prior input before changing a research copy. A changed plane must be in the authored setup and match the measured parent in both saves.

## Evidence and limits

The original four-case comparison on SOLIDWORKS 34.4.1, generation 19000, matched both selected switches. Full support verification held because both branch planes were attached directly to the principal plane. The original score digest remains `d173a1ac464e4e2b06650f8200d64e9e5001631cc34d23e0b70a408969e139de`.

After inspecting these cases, an offline replay through controller custody and the fresh-process receipt verifier matched all eight exposed saves in the registry and working comparisons. The copy verifier refused 32 changes covering removed, self, root and dangling inputs. The 18 prior saves still matched their frozen control digest, with 48 preserved and 22 recovered input lists.

## Independent nested controls

The frozen research runner `a8be2fa4fff8a0c0098a7af27463054bf7e52447` and reader `2db4199026dc3fbc68c81fa218b1bed62eab7e1e` were evaluated with private capture revision `25a0535aa9a7cdc2d18c8072ee6d9d6ad94520f9`. The [reserved comparison](ProjectionScoring.md) used two disjoint pairs. One switched sketch support between nested branches with a coincident alternative created after the intended parent and before both branches. The other switched the curve source among identical sketches on a nested plane.

One supervised batch completed all four cases without retries. Both SOLIDWORKS 34.4.1 processes exited normally. Eight saves represent four designs. Their hashes were disjoint from the 2,576 recorded training sources and the eight previously exposed saves. Each configured plane parent, sketch support and selected curve source matched on both saves of every case. The scorer replayed all 18 original controls with the same 48 preserved and 22 recovered input lists. Fresh and resumed working-file comparisons reproduced the scored research copies for all eight new files after normalizing only source paths. All eight strict reads were reused on resume.

| Record | SHA-256 |
| --- | --- |
| Frozen baseline | `9b1ff85aa1d330badfce7b35722c063d0480d35bb89ff592181c5e553bdf632a` |
| Owner receipt file | `b85350b4108f6bf91ab4a26eccdee89d5d5a522e3702dd8c2507b46c6e8efdb9` |
| Independent comparison | `ab17c9fd00a3045407ee4d314e65b56b2fdb1fe6fc221ff4d59256cffd72fcf3` |
| Working-file comparison | `fabcf8666e2c41a4dbda55aa063c48b47dd36d36e53c50c6273c41e9e9cb8bb4` |

This establishes the tested parent relationships for format 4, generation 19000. The scorer retains candidate status and disables publication. The remaining graph differences concern the exploded-view inventory, origin, seed profile and seed feature. The plane link inferred via sketch support does not prove a separate direct reference on the curve. General plane construction, full curve operation and suffix decoding, writing and conversion acceptance remain unresolved.
