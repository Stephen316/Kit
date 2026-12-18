# Mate operand occurrence identifiers

`AssemblyMateOperandIds.Observe(entry, documents, output, hash_file, reader)` extends the source-consistent flat endpoint placements with occurrence and component IDs read directly from the pinned assembly's `swXmlContents/COMPINSTANCETREE`. It requires unique root IDs and checks the XML owner and configuration against the pinned working document and component sources. Missing, duplicate or conflicting values remain held. These IDs are source fields; their relationship to the native API is not assumed.

`Compare(entry, documents, working_output, hash_file, reader, capture_output, receipt_pin, source_root, source_revision)` replays a separately verified native fixture receipt through `AssemblyMateCorrelation.CompareVerified`. It compares native component IDs only for a byte-identical assembly with matching mate, endpoint, occurrence, component source and configuration. It reports equality or difference as a source-specific observation, not a transferable rule.

Offline verification on the retained three-mate assembly bound six endpoints to occurrence/source-ID pairs `(4, 23)` and `(7, 24)`. Invalidating one child document pin held only its three endpoints. No qualified native mate receipt was available to exercise `Compare`, and no vendor application was started.
