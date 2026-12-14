# Concurrent failure replay admission

The research controller verifies the cluster occurrences and prepares the canonical native capture seal outside its SQLite write transaction when running `failure-replay`. It rechecks the original job, native result, receipt, definition and fingerprint before atomically recording the seal, replay job and request. Concurrent requests for the same replay share one job and seal. Existing decoder cache writes can finish during occurrence verification and seal preparation.

An operator can recover a failed sealed replay once by selecting the original decode job and providing the previous failed replay receipt.

```text
kit research controller --store STORE failure-replay --cluster CLUSTER --job ORIGINAL_JOB --retry-receipt FAILED_RECEIPT --retry-authority AUTHORITY --retry-authority-sha256 AUTHORITY_SHA256
```

The private operator authority binds the canonical local store, cluster, failed receipt, the hashes of both fix files and the passing process proof for those exact files. The prior sealed replay must match the selected original job's replay definition and record the recovery write-lock failure. The recovery uses the same canonical native capture seal, preserves the failed job and records a separate bounded job. Another occurrence projecting the same replay definition returns the existing job.

The process regression runs two concurrent controller requests and a separate recovery cache writer. Both occurrence verification and seal preparation allow the writer to settle. The requests produce one replay job and one seal. The regression also checks one authorized additive recovery across two equivalent occurrences and rejects a different definition. The fixture makes zero SOLIDWORKS or model calls.
