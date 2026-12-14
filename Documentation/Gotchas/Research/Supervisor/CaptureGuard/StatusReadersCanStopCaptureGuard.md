# Status readers can stop the capture guard

## Expectation

Reading a guard status file should not end capture supervision.
Atomic replacement should preserve the last valid snapshot during publication.

## Actual behavior

On 2026-12-10, the combined capture guard stopped during status publication.
Its candidate recorded `PermissionError(13, 'Access is denied')` at 07:03:00.
A programme PowerShell status read occurred at the same time.
The original publisher retried neither its regular publication nor its final failure publication.

A Windows process smoke held the destination with read and write sharing but without delete sharing.
Replacing that destination reproduced the exact exception and native error 5.
Windows sharing rules require delete sharing for replacement while a reader remains open.
See [CreateFileW](https://learn.microsoft.com/en-us/windows/win32/api/fileapi/nf-fileapi-createfilew).
The historical conflicting handle was not captured, so its specific owner remains unproven.

## Workaround

Use the [bounded status publisher](../../../../../re/automation/Operations/CaptureGuard/PublishStatus.py) for the combined operational guard.
It retries transient permission failures and leaves supervision running if the bounded attempt remains busy.
Retain the publication log and check both the status timestamp and process identity.
Prefer short status reads, and close every read handle promptly.
After a guard exit, seal fresh adoption receipts before restoring supervision around any live native owner.

The real restored guard survived a seven-second protected status reader and resumed publication after release.
See the [restoration evidence](../../../../Changes/Research/Workers/SolidWorks/Operations/CaptureGuardRestoration.md).
