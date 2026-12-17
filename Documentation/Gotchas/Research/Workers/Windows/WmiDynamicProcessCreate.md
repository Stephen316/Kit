# Dynamic WMI process creation can resolve a property

## Expectation

Calling `Create` on a dynamically obtained `Win32_Process` class starts the supplied command.

## Observation

The combined guard handover received `TypeError: 'int' object is not callable` from the dynamic pywin32 `Create` member.
The previous guard had exited, while the adopted Run04 supervisor remained alive.
No capture process was terminated.

## Workaround

Use the established PowerShell `Invoke-CimMethod -ClassName Win32_Process -MethodName Create` launch.
Supply a client-only `Win32_ProcessStartup` instance with `ShowWindow` set to zero.
Verify the returned process ID and zero return value, then read the new guard status and adopted supervisor identity.
The replacement launch returned process 22372 and status zero.
The guard reported process 16300 with the original supervisor 40472 adopted.

See the external `RuntimeGuard\CombinedHandover.json` receipt and [combined capture pin](../../../../Changes/Research/Workers/SolidWorks/Operations/CombinedCapturePin.md).
