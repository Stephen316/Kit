# Partial SOLIDWORKS draft case proposals

This entry records the original run. The [constraint-aware update](SolidWorksConstraintDraftCases.md) changes the generator and current counts.

The [offline case tool](../../../../re/solidworks/RecipeDrafts20261217/Cases/README.md) creates reproducible proposals for single-control numeric drafts. It records the seed, verified source revision, draft hashes, held-out seals, outside-bound values, unparsed notes, and blocked-scope proofs. Run the generator and the partial independence checker with the commands in its guide.

The current run covers 109 of 325 scopes provisionally. Eleven scopes have a finite-domain proof of impossibility; 205 remain unresolved. The tool does not parse all fixture and prose constraints or establish vendor legality. The generated cases are not native CAD evidence. The held-out seals detect changes but do not keep values secret.

Two generation runs produced identical SHA-256 hashes, listed in the guide. The partial checker passed on the 109 generated scopes. The default checker reported the incomplete corpus and exited unsuccessfully. No local tests or CAD execution were run.
