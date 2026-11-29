# Recorded context inputs can predate execution metadata

Existing generated-coverage process fixtures inspect sources without an admitted live review request or its verified deadline.
Requiring execution metadata during offline inspection caused the shared-suite shards to fail with a missing deadline key.
Older recorded settings can also omit service-tier metadata.

The context builder now preserves those fields when supplied and omits them when absent.
It does not invent a fresh deadline or a fallback service tier for older records.
The authenticated runtime still requires verified deadline and service-tier metadata before model execution.
Offline context compatibility does not authorize account execution or approval.
