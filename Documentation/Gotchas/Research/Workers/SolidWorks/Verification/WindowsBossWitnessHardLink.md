# A Windows sandbox can block Boss witness publication

Write access to the private witness directory can allow the constructor to
write its temporary file. The same sandbox can still return `WinError 5` when
the constructor creates the atomic hard link for `Candidate.SLDPRT`.

Use a private destination and a Windows execution context that permits the
constructor's existing hard-link publication. Check the final candidate
digest after publication. [Offline witness preparation](../../../../../Changes/Research/Encoder/Promotion/SolidworksBossLifecycleWitnessPlan.md)
