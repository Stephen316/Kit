# Combined capture compilation requires the numeric assembly

## Expectation

An attachment-diagnostic fixture that compiles the complete capture can reuse its original assembly references.

## Actual behavior

The exact binary64 parser adds `BigInteger` from `System.Numerics`.
Combining the diagnostic fixture and parser without that assembly fails compilation before attachment verification.

## Workaround

Include `System.Numerics.dll` in the fixture's `Add-Type` references.
Run the complete diagnostic process probe against the combined source.
Keep its original real ROT, process identity, and failure-preservation assertions.
