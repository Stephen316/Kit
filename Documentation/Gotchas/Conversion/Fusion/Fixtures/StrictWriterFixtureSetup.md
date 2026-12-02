# Strict native publication is not fixture generation

A JSON inspection test can fail before reaching its serializer when fixture setup invokes a strict native writer. Fusion publication requires valid independent measurements for the exact generated archive. A freshly generated fixture without those measurements must be refused.

Use a hash-pinned committed archive for the inspection boundary. Check strict refusal and destination preservation explicitly, and retain read/write/read equality for JSON. Do not weaken the writer gate or invent measurements to make fixture setup succeed.

The [native JSON fixture repair](../../../../Changes/Fusion/Adapter/NativeEvidence/DirectJsonNativeFixture.md) records the failed candidate and process verification.

When a case needs independently authored dimensions or candidate generation, use the public SDK's explicit `allow_carrier=True` mode. Require zero dropped content and carrier capabilities, and false vendor loadability and application usability. The archive is generated for offline inspection, not qualified publication. The same distinction applies to research preparation and deterministic child emission. Keep strict publication refusals, destination preservation and measurement validation separate. See the [research generation repair](../../../../Changes/Research/Encoder/Generation/FusionUnqualifiedCandidates.md).
