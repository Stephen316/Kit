# Native capture seals must pin the captured verifier source

Expected: running the canonical file-only verifier again would automatically prove that its source and specifications are unchanged from the native capture.

Actual: canonical revalidation checks native observations against the currently loaded verifier. A private spec-whitespace experiment on a legacy catalogue case still passed those checks; it did not establish the original verifier/specification identity. Programmed cases have an additional specification receipt check, but that is not a substitute for source identity across every case.

Before creating a replay seal, require every canonical verifier dependency, shared specification and control hash to match the original accepted capture's `source_pins`. Keep newly introduced cache implementation identity separate. Seal schema 2 records that captured closure and refuses older seals. Reader SDK changes invalidate decoding independently; changes to native verifier/specification dependencies refuse reuse without silently minting qualification under a different guard revision.

The original CD7 capture records all 25 required native dependencies, and their bytes matched the cache delivery's validator closure. Final controller refusal evidence is required after the new guard, independently of earlier cache timing observations.
