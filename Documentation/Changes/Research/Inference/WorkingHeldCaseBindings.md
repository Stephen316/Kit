# Working-file held case bindings

After saving `Challenges.json` and reconciling working documents, the working-file launcher runs held P04 case binding in a fresh Python process when the challenge contains held cohort transitions. The process revalidates the pinned owner snapshot, challenge, overlap and evidence receipts, working reader, document, native owner and exact original cases. It writes a run-local `HeldBindings.json` manifest and immutable per-cohort held transition files. A changed input or conflicting existing transition is refused.

These outputs contain measured-owner predictions for discovery. They do not qualify a decoder, change a supervisor hold or authorize capture. The launcher records a hold if the isolated process cannot verify the evidence. It does not invoke a native application for this step.

A scratch process replayed the retained Run37 challenge and working document through the launcher boundary. It produced two owner-linked predictions in a held transition, with capture authorization false. An incorrect challenge digest was refused. The two cases occupy different original 12-case batches, so neither batch has complete admission evidence. No native calls or shared-state changes occurred.
