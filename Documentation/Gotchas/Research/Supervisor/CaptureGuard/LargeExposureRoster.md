# Exposure identities can exceed the metadata limit

The shared research metadata serializer rejects records larger than 1 MiB.
Putting six complete worker exposure lists into one frozen record exceeded
that limit after the retained native inventory completed. The transaction
did not commit and no freeze report was published.

Keep the complete identities in the exposure database. Bind each worker's
sorted inventory count and SHA-256 digest in the frozen record instead of
duplicating those identities in metadata. Commit the frozen record and its
training ownership in one transaction. Preserve the shared metadata limit.

The [disjoint validation gate](../../../../Changes/Research/Supervisor/Catalogue/Scheduling/DisjointRuleValidation.md)
uses this representation. A compact record does not reduce exposure coverage.
