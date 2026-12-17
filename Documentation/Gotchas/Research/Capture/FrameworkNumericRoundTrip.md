# Framework JSON changes binary64 values

## Expectation

A compiled edit value survives JSON input, native numeric conversion and repeated metadata output with the same binary64 bits.

## Actual behavior

`JavaScriptSerializer` can parse a decimal literal as `decimal`.
`Convert.ToDouble` can then produce a neighboring binary64 value.
Its double serializer can also emit too few digits for a lossless round trip.
Keeping the parsed decimal object fixes some decimal literals but does not fix exponent literals or later double serialization.
Negative zero also needs explicit handling.

## Workaround

Use the capture numeric codec for the entire authoring JSON boundary.
Keep exact comparison and independent native measurements intact.
Create future cohorts with the repaired source pin; preserve existing evidence unchanged.

The [change entry](../../../Changes/Research/Capture/WrittenEditRoundTrip.md) records the regression fixture and executed offline replay.
