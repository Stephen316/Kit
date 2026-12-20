# Dispatcher shutdown can hide the original error

A dispatcher process can still own its lock and have an active repair while its
main thread is already leaving the executor. On 20 December 2026 the process
was waiting for the reader during executor shutdown. Its invocation lacked
`--once`. The reader finished with an empty diff, which did not explain why
the main thread had begun shutdown.

The normal traceback can appear only after executor cleanup. Check the early
dispatch failure record and worker state first. Let active workers finish and
use the supervisor after exit. The isolated malformed-index replay demonstrates
the ordering without identifying the cause of the live incident.
