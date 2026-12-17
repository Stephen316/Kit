# Working SOLIDWORKS files

Pass one or more local paths to RunSolidWorks.py with the configured profile.
Directories are scanned recursively for parts, assemblies and drawings.
The isolated SDK reader searches the selected tree for components, retries
strict failures in partial mode and records per-file findings in Retry.json.
Resume with --resume RUN_DIRECTORY. Clean unchanged parts are reused.
Assemblies are read again because linked files can change.

An outside folder containing a malformed part, renamed part and assembly
produced two documents and three holds. Missing components and diagnostics
remain visible. Drawings are held. No geometry payloads, rule learning or
native acceptance are supplied by this offline path.
