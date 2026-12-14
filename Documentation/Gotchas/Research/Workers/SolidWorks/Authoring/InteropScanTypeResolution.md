# No-build C# analysis cannot resolve installed interop types

## Expectation

A same-type cast finding identifies a conversion that can be removed without changing the registered interop contract.

## Observed behavior

The 2026-12-14 no-build C# scan reported three same-type casts with an unknown expression type. Its own diagnostics reported 71 percent resolved call targets and 79 percent expressions with known types. Reflection on the registered SOLIDWORKS interop reports that `CreateCircleByRadius` returns `SketchSegment`, which implements `ISketchSegment`, and `GetDimension2` returns `Dimension`, which implements `IDimension`. Their casts can be removed. `ISketchSegment` is not assignable to `ISketchArc`, so arc access still requires a checked interface conversion.

The same scan flagged `Path.Combine(output, "routine-shutdown.json")`. The second argument is a fixed relative filename, so it cannot discard the first path. The current enforcement nevertheless treats the diagnostic as blocking; this observation does not waive the gate.

## Workaround

Check the exact registered interop signatures and compile against that installed assembly before changing conversions. Keep the explicit arc interface check. Do not remove required conversions or suppress scan findings to obtain a green result. Track unresolved analyzer findings separately from native application acceptance.
