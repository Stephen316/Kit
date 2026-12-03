# Planning reconstruction checks need the committed baseline

The generated-coverage process fixture uses Git HEAD as its trusted before revision and copies the checkout inputs into an isolated proposed revision. Running it during an uncommitted base integration therefore includes the entire integration as fixture changes. A valid or additional-input case can refuse complete coverage because unrelated large register and generated changes are present.

Finish the inspected merge, regenerate planning outputs and verify freshness, then commit the combined baseline locally before running the real reconstruction/refusal cases. Retain the refusal assertions and inspect the actual changed-file inventory. An uncommitted-baseline failure does not authorize weakening source or generator verification.

The PR #397 register integration reproduced this with the owning register, backlog and several generated views in the fixture diff. The intended fixture changes only Links.json and the two large board outputs, plus its explicitly selected mutation.
