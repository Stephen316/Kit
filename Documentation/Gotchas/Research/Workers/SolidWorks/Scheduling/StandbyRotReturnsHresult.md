# Standby registration returns an HRESULT

The standby probe expects to detect a registered SOLIDWORKS PID moniker without retrieving its automation object. The pywin32 `IsRunning` wrapper returns the raw HRESULT. A disposable registration returned `1` before registration and `0` after registering the same moniker. A Python truth test would reverse those two outcomes.

Compare `IsRunning` to zero before marking a process ready. Continue to verify the held PID, creation time and empty application when the phase attaches. [Windows `IRunningObjectTable::IsRunning` contract](https://learn.microsoft.com/en-us/windows/win32/api/objidl/nf-objidl-irunningobjecttable-isrunning)
