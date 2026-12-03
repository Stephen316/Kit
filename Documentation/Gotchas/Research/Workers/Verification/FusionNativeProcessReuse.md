# Fusion stage process IDs can repeat across fresh lifetimes

## Expectation

A process ID in an archived stage report identifies one fresh Fusion lifetime throughout the batch.

## Actual behavior

Two legacy stage reports in the circular-span campaign recorded the same Windows process ID at different times. Their raw reports did not record an independent process creation timestamp. Timing and distinct source or transport hashes cannot by themselves establish distinct process lifetimes.

## Workaround

Bind each stage to a recorded process creation time and its authenticated owned shutdown before counting it as a fresh lifetime. Preserve older raw reports. When required, repeat the exact stage and its bracketing control in a newly witnessed lifetime. The [Fusion span audit](../../../../../re/Fusion/SwarmSpanNativeAudit/README.md) retains the distinction between an individually verified case and a complete packet.
