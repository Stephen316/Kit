# SOLIDWORKS startup observability

Parallel catalogue attempts retain `NativeStdout.log` and `NativeStderr.log` beside `Lifetime.json`. Each stream saves at most 1 MiB while continuing to drain excess bytes. `NativeStreams.json` reports saved and discarded bytes, errors, and whether draining finished. A descendant retaining a pipe can leave the receipt incomplete. Files can be empty when the application writes nothing.

For a failure before verified attachment, `StartupFailure.json` records the held process exit code and, when available, its kernel exit timestamp and elapsed time. It includes up to 20 Application Error or Windows Error Reporting records containing `sldworks`, from a 30 second window around that timestamp. The query scans at most 200 events and caps each XML record at 65536 characters. Query failures and truncation are recorded. The immediate search can miss events published later; time and name matches can describe another process. A null exit code means the process had not exited at observation, not that cleanup caused the failure.

The owned attachment verifier reports whether exit, creation time, session, or executable identity failed and includes observed values in its error. These diagnostics do not establish the cause of the startup failure or change admission, ownership, retry, or resource controls.

Verification: a disposable Windows child emitted more than 1 MiB on each stream and exited with code 1 through the production owned process launcher. Both caps, discarded byte counts and held-handle exit timing passed. A real Windows Application event query returned no matches. SOLIDWORKS was not launched; live startup, matching crash records, remote CI, configured review and merge-queue acceptance remain unverified.
