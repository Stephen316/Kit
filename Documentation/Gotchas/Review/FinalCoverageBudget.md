# Final coverage metadata consumes the context budget

A source list that fits its intermediate context can exceed the fixed 900,000-byte budget after omitted-file counts and generated verification receipts are added. Configured review identified this at PR #409 head `1e96211635d28ad1ce82ddd97c7021b93eccaa7a`. Two actual Git and production-CLI inputs reproduced the final-guard failure without any oversized or binary source.

Measure the complete final context. Trim redundant patches, then explicitly omit source if necessary. Recompute generated verification from the remaining raw sources on every retry; a proof created before its planning input was omitted cannot remain valid. Keep missing source visibly incomplete and retain the final failure when policy alone cannot fit.

[Repair and measured process evidence](../../Changes/Review/CompleteSourceBudget.md)
