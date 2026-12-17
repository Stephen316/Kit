# Generated cohort counts and stopped-guard recovery

Task `B13-SW-GUARD-RECOVERY-PARALLEL-20261210` is owned by the guard recovery implementation agent. It depends on PR #568 and the pinned capture deployment. The scope is a generated-cohort status failure and an incident-bound stopped-guard recovery. No conversion support boundary changes.

`PatchParallel.py` now reads a prepared cohort's ledger counts before appending it to the live entries. Previously the same status loop summarized the newly appended entry before the next refresh and failed with `KeyError('counts')`.

Run `CheckRefill.py SOURCE` with the guard interpreter. It executes the actual patched preparation registration boundary and actual read-only SQLite counts against a temporary ledger, then performs the same-loop pending summary. The focused regression passed. `CheckParallel.py SOURCE` also passed its process policy checks, patch compilation, control preservation and repeated-patch refusal.

`RecoverParallel.py --home HOME --candidate CANDIDATE --receipt RECEIPT` is limited to this stopped incident. It refuses a live former guard, unexpected incident identity, changed source/configuration pins, unknown capture ownership or attempted successor. It archives evidence, preserves original progress baselines and refill counters, and seals exact process identity receipts for surviving owners. It never starts or terminates a process or edits a ledger. Read status with read/write/delete sharing. Use the existing documented WMI detached launch procedure after sealing.

During recovery the former Run08 owner drained naturally. At sealing there were no surviving capture launchers or native owners to adopt. Run09 launched unchanged after the idle boundary. Its sealed serial configuration and reserved case identities were retained because no verified supersession protocol established safe replacement. Future generated cohorts select five workers with the persistent startup/attachment failure fallback from PR #568. Five-process memory and concurrency acceptance remains unmeasured; live recovery does not qualify CAD output.

Exit requires the focused local gate, live advancing status, ordered successor execution, retained custody/pin evidence and current-head configured review. CI and review evidence are separate from deployment. The private operating receipt retains process identities, hashes and commands outside the repository.

Delivery: [PR #569](https://github.com/TryUniCAD/Kit/pull/569), stacked on #568.
