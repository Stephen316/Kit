# Verify a private projection batch before staging

Run the [staging command](ProjectionStaging.md) on the trusted Windows
capture account. In SolidWorksHost.json supply `verification_mode` set
to `fresh_process`, plus `executable` and `interop_assembly` as absolute
paths to the registered SLDWORKS.exe and matching
SolidWorks.Interop.sldworks.dll. The adjacent swconst assembly is required.
Optional inputs are `phase_seconds` (integer from 1 through 86400),
`native_environment` and `capture_startup_profile`. Use the same reviewed
native profile as the worker. Pin the complete host through Records.digest.

The capture checkout prepares the scheduled cases under a temporary
directory in the private run. Its launcher must match the controller's
reviewed RunSolidWorks.ps1. Windows PowerShell invokes the existing
`-Batch -Phase first -CompileOnly` path to check the registered build,
compile the collector and run CheckBatch before any job is submitted.
Source and host checks repeat before submission. A successful report
includes `compiled_batch` and keeps `capture_authorized` false.

On build 34.4.1.1011, four proposed designs compiled using a disposable
private checkout with synthetic written entries. Restart reproduced the
staged record with one disabled job and zero attempts. Missing host paths,
a relative executable, a Boolean timeout, a disallowed environment key,
desktop settings and a wrong assembly filename all failed before enqueue.

This exercise did not start SOLIDWORKS. A job allows one controller
attempt. The author and reopen phases both belong to that attempt.
The check does not attest later launch bytes, licensing, controls,
available capacity or native measurement. Reconcile all owner records
before considering further work after an interruption.
