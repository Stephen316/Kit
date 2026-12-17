# No-build analysis can lose native interop types

## Expectation

The hosted C# scan should resolve the types used by the registered native sketch
collector and analyze its actual source boundaries.

## Observed behavior

The no-build scan for PR #599 at `c6e695c09f80425b138bb3da1655b8fa77b00b78`
reported missing SOLIDWORKS and `System.Web.Script` namespaces, conflicting
collector declarations and unknown expression types. The retained SARIF reports
71% resolved call targets and 79% known expression types. The scan still blocks
12 first-party findings. The exact registered interop compiled the collector in
compile-only mode; that does not make the hosted scan pass.

## Workaround

Keep the findings and required gates active. Compare interop signatures and
compile the exact source before considering any code repair. An accurate hosted
analysis needs legitimate dependency access and separate compilation boundaries;
no supported complete setup has yet been verified. Do not copy vendor binaries
into the repository or exclude source to obtain a passing scan.

Evidence: [C# scan artifact](https://github.com/TryUniCAD/Kit/actions/runs/49328507015/artifacts/16774903229)
and [interop verification](https://github.com/TryUniCAD/Kit/pull/599#issuecomment-7703734172).
