# Refuse unsupported Fusion source extensions

Fusion’s ordinary encoder accepts the standard source record carried by its strict reader. It refuses nonempty source attributes, version extensions, and a source record for a different format. The original source path and digest remain available as provenance when an existing qualified archive is re-encoded.

Before this change, the native-state encoder fed the complete caller-supplied source record into its own readback comparison. A nested manufacturing release record could pass that check and disappear from the actual output. The refusal now runs in the shared encoding path, before the writer publishes any archive bytes.

The [source extension gotcha](../../../../Gotchas/Conversion/Fusion/State/FusionSourceExtensionsAreNotEncoded.md) records the affected boundary. The source-free circular-span preparation has its own narrower, model-only source contract.


## Verification

The shared reproduction found that the original SDK and CLI wrote byte-identical Fusion archives for the clean model and a model carrying nested release metadata. With the guard, the clean archive still matches the producer bytes. Direct encoding, SDK writing, and both CLI entry points refuse the extended model. The rejected SDK and CLI operations retain the existing destination bytes. The CLI validates Fusion geometry separately and passes the original source record to the selected writer. JSON export preserves the release record. Seven integration cases passed across direct encoding, SDK writing and conversion, and both CLI entry points.
