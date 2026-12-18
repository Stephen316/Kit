# Working key-zero property scopes

`WorkingProperties.Properties(doc, source, sha256)` now reads the key-zero native property manager from the source bytes instead of relying on the SDK's diagnostic metadata as the manager proof. It requires the complete empty file owner and, when present, the concrete empty cut-list owner, plus an empty configuration-0 property scope and empty document summary and custom XML. It binds the decoded document to the source hash, rechecks the input after reading, and records the property and XML stream hashes. A file-only manager stays distinct from a concrete cut-list owner; nonempty, ambiguous or unsupported scopes hold.

`AttachScopes(doc, evidence)` attaches these empty scopes as research metadata and retains the original SDK diagnostic. This does not change SDK acceptance or establish native writeback. The existing strict `WorkingFiles.ReadOne` property hook continues to call both functions.

Offline strict working-intake checks passed for the two supplied hole parts with source hashes beginning `30c13733bb99` and `51c3ab86041e`. Both retained the SDK diagnostic and attached the independently checked empty file, configuration and cut-list scopes. A retained P01 control preserved its absent cut-list owner; a mismatched document/source pair, a changed scope pin, and the nonempty `CircularProperties.SLDPRT` control held. No vendor runtime was called.

Strict RunSolidWorks.py reads record the SDK empty-manager information
message in `recovered_diagnostics` after attaching verified empty file,
cut-list and configuration scopes. The original document diagnostic remains.
Only this exact resolved message leaves the retry queue. At 944805aa34
the blind and through-all controls both completed fresh and resumed reads
with exit zero and no pending retries with learning disabled. Native
qualification and publication remain separate.
