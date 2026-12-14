# Failure replay seal preparation can block decoder writes

Seal validation looks like a read operation, but running it inside a research ledger context holds SQLite's `BEGIN IMMEDIATE` write reservation. While capture files are hashed and revalidated, unrelated decoder cache writes can exhaust the database busy timeout and fail their attempts.

Prepare the seal through a reader outside the write transaction. Recheck the accepted native identity and admit the job and seal in a brief writer transaction. The concurrent failure replay process regression exercises this boundary using the ordinary controller and cache store.
