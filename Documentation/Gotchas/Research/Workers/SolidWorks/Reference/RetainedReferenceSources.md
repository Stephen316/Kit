# Retained reference sources

The fresh and retained PowerShell hosts compile shared program files.
Registering references only in the fresh host made the retained host fail
to compile BuildReference even for unrelated recipes. Include ReferenceBuild.cs
and ReferenceRead.cs alongside the shared program list in both hosts.
A compile-only replay against the installed interop reproduced the missing
method and then compiled all 40 retained sources without starting CAD.
