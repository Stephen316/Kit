# Green holdout d1 driver save

The [source](Source.json), [prepared candidate](Candidate.f3d), and [edited save](Edited.f3d) retain their original bytes. The Green V2 native bracket independently edited d1 from `8.93750 mm` to `11.183 mm` in Fusion `2706.1.17`. The d3 expression stayed `29.31500 mm`. The exact edited save reopened in a fresh process. The candidate input came from producer revision `1ec688c8007977f23b6b0f403dd30fa4267d1904`.

The test verifies strict SDK and CLI parity for the current model. The saved derived texture box matches the preceding baseline expectation. Applying the same check with the edited model as the prior state fails. The alias and texture mapping remain separately reported. This fixture carries no publication receipt.
