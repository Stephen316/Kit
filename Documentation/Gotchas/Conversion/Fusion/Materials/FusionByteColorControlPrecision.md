# Fusion color controls measure byte channels

## Expectation

An independently authored Fusion control can match any normalized RGBA value that the interchange model stores.

## Actual behavior

Fusion’s `Color.setColor` and `Color.getColor` methods use integer channels from 0 to 255. Values such as `0.75`, `0.50`, and `0.25` have no exact matches at that precision. The sealed amber and teal requests use those fractions. Their nearest byte controls, `[191, 128, 64, 255]` and `[64, 191, 128, 255]`, can compare effective byte appearance. They provide no measurement of the exact source fractions or of the precision of saved shader values. [Color.setColor](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_Color_setColor.htm) [Color.getColor](https://help.autodesk.com/cloudhelp/ENU/Fusion-360-API/files/core_Color_getColor.htm)

## Workaround

Keep the original candidate bytes, source colors, and unqualified state. Freeze a separate candidate and independent control using channels computed as `n / 255`. Record the byte RGBA and full saved material and appearance evidence independently. Require evidence for the source precision whenever a future writer admits colors beyond the measured scope. [Sealed quarter-channel receipt](../../../../../re/Fusion/SwarmSpanNativeAudit/SpanPreparation/PublicCandidateReceipt.json) [Sealed byte-aligned receipt](../../../../../re/Fusion/SwarmSpanNativeAudit/SpanPreparation/ByteColor/PublicCandidateReceipt.json)

The earlier byte-aligned candidates used binary64 `n / 255`. Keep that packet as a distinct experiment. For the next independent comparison, endpoint channels (`0` and `1`) agree across byte, binary32, and binary64 representations. Another packet explicitly requests values promoted from saved binary32 for two measured opaque palettes. Eight control saves matched division by 255 followed by binary32 rounding. Six gray controls distinguished it from multiplication by a binary32-rounded reciprocal. This evidence covers only the measured palettes and does not establish that Fusion always uses that rule. Match finish values, including roughness, separately from color. [Sealed endpoint receipt](../../../../../re/Fusion/SwarmSpanNativeAudit/SpanPreparation/EndpointColor/PublicCandidateReceipt.json) [Saved palette measurements](../../../../../re/Fusion/SwarmSpanNativeAudit/SpanPreparation/SavedColor/README.md)
