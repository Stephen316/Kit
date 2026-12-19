# Measure native SOLIDWORKS reference-curve segments

The catalogue capture worker uses one geometry adapter for composite curves,
helices, reference-point curves, spirals, and curves through XYZ points. The
adapter tries the typed iterator, then the segment array and object iterator. It also checks for a wire body or direct curve or edge on the
feature. The feature definition continues to supply the authored controls.

Each measurement records the segment count, reported native count, raw COM
wrapper and recognized interfaces, trim parameters, endpoints, length and
geometry samples. A failed measurement lists the paths tried and their results
in the rejection receipt. Run the existing catalogue capture to collect this
evidence at authoring, reopen and rebuild.

PowerShell `CompileCheck.ps1` printed `compiled`. API preflight reported zero
errors and 502 warnings. Live capture must confirm three composite segments
and one segment for each other recipe, with native trim and endpoints that
pass the existing geometry checks.
