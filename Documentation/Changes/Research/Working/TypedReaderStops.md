# Independent typed-reader stops

`re/automation/InferenceGrid/Authoring/Independent/TypedStops.py` collects source- and reader-pinned typed graph traversal evidence in isolated bounded processes. The record contract, filtering, cache, resume behavior, failure categories, caveats, and comparison required with the operator's unavailable staged Windows version are in [the acceptance notes](../../../../re/automation/Acceptance/TypedStops/README.md). This is an independent producer, not a replacement or an asserted equivalent.

The pinned reader accepts ordinary generation 19000 Config-0 only; other generations and configurations are held rather than presented as successes. Reader cursor positions are stream-relative. On failure inside a sized section, its `finally` restores the outer cursor, so the retained section cursor supplies the actual stop position; the restored outer cursor is not a valid substitute. The source application build is not established and is reported as unknown. A first stop and document-level feature co-occurrences do not establish a feature cause or shared dispatch.

The relation schema-1 decoder is owned separately and is not changed here. All findings are research observations, not semantic qualification or native acceptance.

## Process checks

`/tmp/py314/bin/python -B re/automation/InferenceGrid/Authoring/Independent/CheckTypedStops.py --run /tmp/full2` completed at the pinned reader revision. It checked the relation stop and section cursor, a deliberately damaged file as unclassified, repeat reuse (three of three), isolation of one corrupt record while a new source ran, timeout and memory limits as infrastructure, SIGKILL resume, and invalidation after independently changing the reader revision and the rule file. These checks establish process behavior, not loader semantics.

## Corpus observation

The two finished runs yielded 294 admitted source paths (288 distinct source hashes); 271 paths traversed the attempted linked streams and 23 reached typed stops. A repeated wake reused all 294 paths without launching a worker. The 23 stops form six grouped paths; relation schema 1 occurs in 11 distinct source hashes. The compact roster, checksummed records, ranked table, field/branch evidence and explicit unknown build are retained in the acceptance folder. These observations do not attribute a stop to a feature or qualify an application build.

## Windows portability

The collector uses the existing SQLite exclusive-owner pattern on Windows and
keeps the existing flock on Linux. Windows workers use the existing suspended
job launcher with a per-process committed-memory limit; Linux retains its
address-space limit. These limits are not identical: Windows limits committed
virtual memory, not all reserved address space. A missing pywin32 installation
or a failed job limit prevents the collector from running rather than silently
removing the limit. Use a short local store path and install the locked pywin32
development extra. Existing records and cache-key inputs are unchanged, although
the collector change itself changes the rule hash and invalidates prior records.
Do not run Linux and Windows collectors concurrently against the same store:
their ownership locks are different. Real Windows execution remains unverified.

Reservation paths now use the same slash normalization as discovered paths,
so a Windows separator mismatch cannot bypass the pre-read path exclusion.
Publication also retries transient Windows sharing and lock violations using
the existing bounded gap-status retry pattern. See the
[reservation-path gotcha](../../../Gotchas/Research/Readers/Working/TypedStopsWindowsReservedPaths.md).

After the portability change, the Linux process check above exited zero. It
discovered 46 sources, reused all three repeated records, held one damaged
record while processing a new source, classified timeout and memory as
infrastructure, resumed after SIGKILL, and invalidated on reader and rule
changes. This does not verify Windows.
