# Native prerequisite pin checks

The SOLIDWORKS native batch validates each copied prerequisite before execution and again after each configured phase. Paths must stay inside the batch root, avoid reparse points, match their declared native extension, and retain their SHA-256 pin. Single configured execution applies the same checks.

This protects the native boundary independently of Python preflight. It does not implement assembly or drawing authoring, measurement, or acceptance. It does not prevent changes between a hash check and a vendor API read.

Verification: the complete configured authoring source compiled against the installed SOLIDWORKS interop in Windows PowerShell 5.1 without starting the application.
A synthetic pinned file passed the native validator and changed bytes were rejected.
