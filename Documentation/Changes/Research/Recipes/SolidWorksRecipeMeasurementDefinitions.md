# SOLIDWORKS recipe measurement definitions

Adds an offline schema, deterministic conservative extractor, gap inventory, draft validator, synthetic observation examples and comparison CLI for proposed SOLIDWORKS recipe measurements. See the [measurement guide](../../../../re/solidworks/RecipeDrafts20261217/Measurements/README.md) for formats and commands.

The extractor indexes all 325 revised draft scopes and merges 5,874 proposed source-bound checks from 35 normalised families. A total of 295 scopes have at least one check in all five phases; none of those counts establishes complete coverage. Normalised source passages are hashed to detect changes before extraction. The inventory retains 8,569 records for requirements needing manual reconciliation, including partly represented passages. Forty-five missing scope-phase pairs remain unresolved and are indexed with source hashes in the phase dispositions file. The comparator requires complete observations for the extracted scope and phase and refuses malformed inputs.

All definitions and tolerances are unverified research hypotheses. The fixtures are synthetic, not CAD output. A partial comparison pass is not native verification or product qualification. No CAD application or network is used by the scripts.

## Verification

`ExtractDefinitions.py` reported `scopes=325 definitions=5874 scopes_with_definitions=325 gap_records=8569`. `CheckDrafts.py` reported `catalogue=585 written=260 expected_drafts=325 drafts=325 measured_citations=110 errors=0`. The four synthetic pass fixtures returned exit 0 and the two synthetic fail fixtures returned exit 1. No native CAD verification was performed.
