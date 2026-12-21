# A completed batch can omit a rejected sample's bundle

SolidBatchWorker can finish a controller job with a native rejection in
one case and verified bundles for its siblings. The rejected case has no
bundle. At 1200e827a5, a synthetic replay rejected the incomplete roster
twice but left all six sibling archive identities outside the private
exclusion ledger. The controller refused another attempt.

Keep the completed job, artifacts and private store intact. Follow the
[exclusion procedure](../../Changes/Research/ProjectionRejections.md)
before considering other validation work. Never count the successful
siblings as independent validation after disclosing them.
