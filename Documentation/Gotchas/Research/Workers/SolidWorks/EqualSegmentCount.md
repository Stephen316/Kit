# EqualSegment count requires measured validation

## Expectation

The installed `ISketchSegment.EqualSegment` help describes its second argument as the number of segments or points.

## Observed behavior

A retained 2026 capture of `sk-segment` passed the sketch-segment enum and 3 for a 30 mm line. It reported four equal 7.5 mm line segments and failed the three-segment checker. This is one observation and does not establish a general API rule.

## Workaround

The candidate capture requests 2 and refuses any result except three nonconstruction 10 mm lines; the reopened checker also verifies their positions. The requested 2 behavior has not been measured yet. Keep the case held if either check fails, and do not infer general count semantics until independent captures confirm them. Evidence: `Registry/g2/Batches/02161194d5bc21fc/Native/Case51c1115be1795389/sk-segment/measurements.json`.
