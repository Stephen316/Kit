# Fusion preparation must check retained interchange payloads

The ordinary interchange JSON adapter filters payload records before returning the document. Routing `kit prepare-fusion` through that adapter would let the candidate gate inspect a graph with those records already removed.

Use the validated `CadDocument.read_json` deserializer at this command boundary. It retains the typed document members for the candidate gate to check before generating or staging output. The general conversion JSON reader still uses its existing filtering policy.

See [Fusion circular span preparation](../../../Changes/Fusion/Adapter/Preparation/FusionNeutralSpanPreparation.md).
