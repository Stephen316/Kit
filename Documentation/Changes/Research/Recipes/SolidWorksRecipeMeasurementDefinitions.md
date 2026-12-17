# SOLIDWORKS recipe measurement definitions

Adds an offline schema, deterministic conservative extractor, gap inventory, draft validator, synthetic observation examples and comparison CLI for proposed SOLIDWORKS recipe measurements. See the [measurement guide](../../../../re/solidworks/RecipeDrafts20261217/Measurements/README.md) for formats and commands.

The extractor indexes all 325 revised draft scopes but emits only source-bound checks: 365 definitions in 44 scopes. Ten appearance scopes include normalised geometry checks in all five phases, but their presentation-specific and other requirements remain unconverted. Another 281 scopes have no executable definition. The normalised source passages are hashed to detect changes before extraction. Prose, family metadata and reviewer suggestions not mechanically converted remain in the gap inventory; even populated scopes have unconverted requirements. The checker verifies the 325 draft IDs against 585 catalogue IDs minus 260 existing written recipe IDs, 15 required fields and status, citation file existence, unseen holdout values and invalid cases. The comparator requires complete observations for one extracted scope/phase and reports per-check deltas; it refuses malformed or non-finite input, missing or mismatched units, and empty comparison sets.

All definitions and tolerances are unverified research hypotheses. The fixtures are synthetic, not CAD output. A partial comparison pass is not native verification or product qualification. No CAD application or network is used by the scripts.

## Verification

`ExtractDefinitions.py` reported `scopes=325 definitions=365 scopes_with_definitions=44 gap_records=6604`. `CheckDrafts.py` reported `catalogue=585 written=260 expected_drafts=325 drafts=325 measured_citations=110 errors=0`. The synthetic examples and their expected failures are listed in the measurement guide. No native CAD verification was performed.
