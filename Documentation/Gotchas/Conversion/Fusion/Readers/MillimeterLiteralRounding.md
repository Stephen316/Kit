# Millimeter literals can differ from division by ten

## Expectation

Dividing a millimeter driver by ten produces the same stored double as evaluating its literal expression in Fusion.

## Actual behavior

All 997 observed millimeter literals match binary64 multiplication by 0.1. Division by ten differs in 560 rows, including 52 held-out observations. In the recovered two-sided case, the native value for `12.625 mm` was `1.2625000000000002` cm before rebuild, while the old saved cap still used `1.2625` cm. Rebuild moved the cap to agree with the driver.

## Workaround

Keep the original literal and saved values when reading. For newly authored candidates in the measured request scope, derive the driver and cap stations from the same evaluated centimeter value. Validate the exact output graph before rebuild and after reopen. See the [native literal audit](../../../../../re/Fusion/SwarmSpanNativeAudit/ExpressionUnits/README.md).
