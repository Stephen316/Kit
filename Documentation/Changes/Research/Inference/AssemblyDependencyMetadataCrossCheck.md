# Assembly dependency metadata cross-check

`AssemblyDependencyIdentity.Check(assembly_path, assembly_sha256, definition_id, candidate_path, candidate_sha256, reader)` compares a pinned assembly part definition with a pinned candidate part's own saved XML metadata. It checks document type, creation time, configuration name and id, configuration flags and last-modified stamp with the exact clean reader revision. It reports `metadata_conflict` for differences and `metadata_consistent` for equality. It reports stored paths and local file IDs separately; it does not use a filename to establish identity.

These fields can reject an inconsistent candidate, but a mismatch does not prove that the candidate is stale and matching metadata does not prove byte-identical revision identity. This is a bounded part-dependency check, not a component link, native load test, independent format qualification or conversion acceptance. Missing or ambiguous metadata is refused.

On the retained assembly, definitions 5 and 8 matched the corresponding pinned candidates' creation times and last-modified stamps (121 and 254). Swapping the second real part into definition 5 produced conflicts in creation time and stamp. An incorrect candidate SHA-256 was refused. No authentic stale revision was available to test, and no native calls or shared-state changes occurred.
