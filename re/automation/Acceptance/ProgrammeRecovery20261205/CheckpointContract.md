# Checkpoint provenance contract

Observed source: bdc44435bbad1bbf73b096e3feddaf335d8ad0a6, DesktopCheckpoints.py and SolidBatchWorker.py.
The producer adds desktop_checkpoint after VerifySolid through _remember. Its sha256 is Records.digest of the schema-1 checkpoint record, not the file-byte digest. The reused field is a bool indicating whether _remember followed load or seal. It is not a new native acceptance result.

The checkpoint record contains schema, binding_sha256, capture, group_manifest, files, stock_control_sha256, outcomes and exhausted. The namespace digest binds execution, the full original source-pin list, host descriptor and executable/interop hashes. _inspect binds the scheduled group manifest, owner manifest hashes, all native lifetimes, retained documents, configurations, controls and canonical outcomes. The accepted report preserves the reference independently of canonical VerifySolid output.

The adapter preserves two claims: deterministic canonical report equivalence, and independently validated checkpoint provenance. It never removes the annotation from originals. The original captured producer and caller source pins must match. The exact raw record and typed provenance receipt are immutable artifacts and are verified during replay. Original host/binary hash evidence remains required; no CAD process is launched.

The initial composed-source proof refused the annotation before decoding. The mismatch was solely the additional desktop_checkpoint field. No geometry, control, owner, archive, source-pin or measurement mismatch was observed. Positive process acceptance and tamper/mismatch refusals remain required before this contract is treated as implemented evidence.
