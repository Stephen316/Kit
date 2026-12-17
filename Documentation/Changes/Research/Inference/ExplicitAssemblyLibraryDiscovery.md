# Explicit assembly library discovery

`AssemblyLibraryDiscovery.Discover` takes a pinned strict assembly receipt and document plus explicit mappings from native directory prefixes to local library roots. Each mapping supplies exact relative paths and SHA-256 file pins. It rejects conflicting mappings, traversal, redirects, file-type mismatches and changed pins. Missing or unpinned references remain held. Results are candidates, not proven native component identities or automatic document links.

With `challenge=True`, discovery runs the offline missing/present component challenge in private temporary directories. The challenge checks reader behavior but does not establish that a candidate is the native component revision. The caller must pass the pinned working reader and clean control revision. No native application is invoked.

A scratch process inspected the retained working assembly and an explicit mapping for its native component directory. Two exact relative paths with pinned local files were discovered, and the offline challenge observed both candidates becoming linked with holds when present. Separate checks refused a conflicting mapping, a traversal path and a changed file pin. Candidate identity and native acceptance remain unestablished; no native calls or shared-state changes occurred.
