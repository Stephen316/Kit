# Verify process state after a WMI dispatch error

During the approved capture handover, a Python WMI wrapper returned an integer for the `Terminate` member.
Calling that member with `(0)` raised `TypeError: 'int' object is not callable`.
The original owner tree was absent when independently inspected afterward.
The exception therefore did not establish that the stop had failed.

Treat the process state as unknown after this dispatch error.
Verify each recorded process identity before another stop attempt.
Verify that native processes and open attempts are absent before recording a batch boundary.
Use PowerShell `Invoke-CimMethod -MethodName Terminate` for an explicit method invocation.

The handover receipt retains the original WMI identities and the independent post-error checks outside the repository.
No live native case was targeted during the incident.
