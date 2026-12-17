# SOLIDWORKS desktop standby

Set `desktop_standby` to an integer from zero to four in a desktop catalogue host with `fresh_process` verification. Zero uses on-demand startup. The configured worker ceiling includes idle and assigned SOLIDWORKS processes. Memory, Windows commit, startup and launch holds can reduce the available pool. A phase with a learned per-process commit cap starts on demand with that cap.

The pool starts each process without a document path. It checks the exact process registration in the Windows running object table without attaching. It discards exited processes, prolonged idle hangs and processes that fail to register within 120 seconds. Discard events and owned exit receipts are recorded apart from phase retries. The phase attaches to the exact PID and creation time, checks for an empty document set, and consumes the process once. A verifier process must have a later creation time than its author process. PowerShell compilation takes place inside each phase.

The phase lifetime records `prestarted`, `process_started` as Unix seconds, `idle_seconds`, `standby_wait_seconds` and `standby_pool_size`. The latter is the configured target. `started` continues to mark the start of phase ownership. The wait field covers elapsed time from the first blocked pool checkout to assignment. `PhaseScheduling.jsonl` records starts, readiness, assignments and discards.

The desktop verifier checks the expected retained document count and refuses a path that is already open. It opens each saved part from a unique session copy, checks the returned path and confirms the document count increased by one. It verifies the copy and original hashes across the open, rebuild and owned stop. The native receipt binds each copy to the original archive. The measurement expectations and original archive paths remain the same. Keep the session copies with the phase and checkpoint evidence.

## Verification

On Windows, the retained worker's C# sources compiled against the installed SOLIDWORKS interop. All seven owned-process scenarios passed, including idle-exit replacement. A separate disposable-process smoke ran four phases per setting. It confirmed four distinct assignments, an idle process exit and replacement, and at most one hosted process at a time. Sampled free memory stayed above 8 GiB. Median assignment-to-attachment time was 2.19 seconds for zero and 1.99 seconds for one. Median assignment-to-exit time was 2.25 seconds for zero and 2.21 seconds for one. This fixture uses a controlled registration delay and measures the process machinery only.

A two-case native admission probe returned `not_admitted` because the live SOLIDWORKS owner was present. Native copy verification and native author and reopen timing remain pending. [Desktop catalogue procedure](../../../../../Tasks/ResearchCommandLine.md)
