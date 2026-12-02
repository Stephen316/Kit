# Positive volume does not establish a solid body

The raw Fusion oracle records `solid`, but the earlier normalizer dropped it. Volume, bounds and topology checks then lacked this independent observation and could not distinguish a receipt explicitly reporting a non-solid body. Preserve the boolean and require literal `true` at every native state; numbers such as `1` do not qualify.

Do not backfill retained native measurements with synthetic flags. A raw-stage byte-pin mismatch also prevents treating a normalized reconstruction as the original measured receipt. Test-only synthetic copies can isolate later rejection guards but do not establish native acceptance. See [behavior and process evidence](../../../../Changes/Fusion/Adapter/NativeEvidence/FusionSolidReceipt.md).
