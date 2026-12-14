# Pywin32 job completion-port binding

Expected: `win32job.SetInformationJobObject` accepts `JobObjectAssociateCompletionPortInformation` with the job's completion key and port.

Observed: the installed locked binding raises `NotImplementedError: Job information class 24 is not supported yet` even though the supplied information-class constant is 7. A real owned allocation probe reproduced this before any process was resumed.

Workaround: use the documented Windows `SetInformationJobObject` API with a correctly sized independent completion-port structure, and read completion messages through the raw API. The completion message's final pointer represents a process ID, not an actual `OVERLAPPED` structure. Do not dereference it as an overlapped operation. The owned allocation probe now receives message 9 with the exact held process PID after a 512 MiB allocation is denied by a 128 MiB process limit.

See [job objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects) and the [experimental catalogue policy](../../../../../Changes/Research/Supervisor/Catalogue/Scheduling/CatalogueLearnedCommitExperiment.md). Normal nonexperimental jobs keep their existing behavior.
