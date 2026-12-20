# SOLIDWORKS preflight receiver and coordinate triage

The offline preflight resolves declared C# string receivers before considering
unresolved SOLIDWORKS method names. It checks the documented `EqualSegment`
entity-type domain and does not compare the listed point, arc, selection and
annotation coordinates with example geometry. These checks do not evaluate
computed expressions or prove that coordinates select the intended entities.
Unresolved receivers can still yield name-collision warnings.

The [warning inventory](../../../Reference/Research/SolidWorksPreflightWarningTriage.md)
retains the 228-warning baseline and identifies groups still awaiting review.
The [framework collision gotcha](../../../Gotchas/Research/Workers/SolidWorks/Verification/FrameworkMethodNameCollisions.md)
explains the remaining receiver limitation.

## Verification

The C# compile check printed `compiled`. The baseline scan reported 0 errors
and 228 warnings; the revised scan reported 0 errors and 188 warnings. No native
capture or SOLIDWORKS session was run. The full warning triage remains unfinished.
