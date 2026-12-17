# Cut endpoint coordinates change axis

The stored blind distance and the cache derived by subtracting endpoints
can differ by multiple floating-point steps. A 0.0006875 metre input produced
0.0006875000000000006 by subtraction. A fixed Z coordinate also missed cuts
on another plane. Read the two coordinate triples, require a single changed
axis, check the endpoint against the authored distance and compare the
subtraction exactly with its own cache. Check the original scalar separately.

The [replay](../../../../../re/automation/Acceptance/MeasuredSource/ConditionalCut.json)
includes depth and endpoint mutations. Other coordinate layouts stay unresolved.
