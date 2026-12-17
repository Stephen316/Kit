# Assembly research program helpers

The SOLIDWORKS research capture helpers construct an assembly from two distinct pinned part prerequisites, read each component's resolved native path and transform, and support an offset change and first-component replacement. Callers provide the configured case file and compiled parameter maps and own the baseline, edit, restore, save, reopen, and healthy-control phases. The helpers refuse unresolved or changed pins, ambiguous component paths, and measured positions that differ from the requested positions.

The helpers are not a complete capture route until integrated with phase orchestration and receipt validation. They have not been run against a live SOLIDWORKS session; assembly editing, document lifetime, and native acceptance remain unverified. A file hash check before and after a vendor API call cannot make the read atomic.

Verification: the complete configured authoring source compiled against the installed SOLIDWORKS interop in Windows PowerShell 5.1 without starting the application.
