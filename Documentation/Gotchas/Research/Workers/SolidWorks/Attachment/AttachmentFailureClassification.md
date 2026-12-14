# Classify attachment failures from final owned lifetime evidence

## Expectation

A failed owned worker should enter bounded group recovery after its native process exit is confirmed.
Its siblings should retain their completed outputs.

## Actual behavior

The PID-only attachment diagnostic omits the former `global_rot` counter.
An older regular expression required that counter and failed to recognize a confirmed registration timeout.
PowerShell can also wrap the diagnostic across lines.

The phase monitor can observe a failed worker before the native process becomes signaled.
Cleanup can then confirm native exit without successfully forcing it.
The earlier `unexpected_native_exit=False` value does not describe that final state.
An access-denied termination error alone establishes neither process survival nor successful termination.

## Correction and limits

Accept both registration diagnostic forms after whitespace normalization.
Require failed worker status, no attachment, and confirmed owned exit for timeout recovery.
Also recognize a confirmed integer exit code when no successful forced stop was recorded.
Preserve the original errors, all lifetime fields, source pins, and the three-attempt limit.

Do not treat a generic identity error alone as retry evidence.
Unconfirmed exit still blocks launches.
A live identity failure that requires successful force cleanup remains a failure.
The native startup cause remains unresolved until separate native evidence identifies it.

See the [incident and change record](../../../../../Changes/Research/Workers/SolidWorks/Attachment/OwnedAttachmentRecovery.md).
