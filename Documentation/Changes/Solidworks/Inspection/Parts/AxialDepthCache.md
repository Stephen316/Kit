# Axial depth cache validation

The SOLIDWORKS rectangle Boss reader now validates cancellation in axial distance display caches against their saved reference points.
The first cache can equal endpoint subtraction instead of the authored parameter.
The second cache must still equal the authored parameter exactly.
This replaces a two-ULP allowance with exact source arithmetic and retains complete typed archive ownership checks.

The correction requires no configuration change.
Use the public reader normally, or follow the [retained replay procedure](../../../../../re/automation/Acceptance/DepthCache/README.md) for research verification.
The geometric branch requires a signed unit basis normal, equal lateral coordinates and endpoints constructed from the authored length.
Unsupported geometry and unexplained cache values remain refused.
The decoder does not use a cache as the driving length.

The [finding and evidence](../../../../../re/solidworks/records/AxialDepthCache.md) identify the exact source, loader owners and native measurements.
Authorized local archive integration verification passed 13 cases, including 12 mutation refusals.
The complete retained replay and its source hashes are recorded in [Evidence.json](../../../../../re/automation/Acceptance/DepthCache/Evidence.json).
PR checks, configured approval and merge-group acceptance remain separate requirements.
No live vendor calls or native output acceptance are claimed.
The broader conversion boundary and SW-AUTO-PIPELINE status remain unchanged.
