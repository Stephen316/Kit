# Retain attachment diagnostic cleanup failures

The passive attachment diagnostic records COM release failures in `release_errors` on the ROT observation. It continues releasing the remaining acquired objects and publishes the observation. Each entry contains the exception type and HRESULT. The change does not alter attachment admission or the owned process lifetime.

On Windows, the existing attachment process probe compiled the diagnostic and capture sources against the installed interop, registered a real ROT marker, and observed an owned process without starting SOLIDWORKS. It also passed a non-COM object to the release boundary and verified that the `ArgumentException` was recorded. This process check does not establish native capture acceptance.

See the [ROT release gotcha](../../../../../Gotchas/Research/Workers/SolidWorks/Attachment/RotReleaseCanInterruptReceipt.md).
