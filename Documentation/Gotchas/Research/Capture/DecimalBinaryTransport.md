# Framework decimal conversion can change compiled edits

The framework JSON parser can return `Decimal` for a compiled binary64 value.
`Convert.ToDouble` changed incident requests by one binary64 step before native unit conversion.
Output serialization then faithfully recorded the changed request.

Parse the decimal's invariant text as binary64 before converting native units.
Verify actual capture parsing and serialization across a process boundary.
Keep requested-value comparisons exact and native measurement checks independent.
See the [reproduced values](../../../../re/solidworks/authoring/RevolveThinTransport.md).
