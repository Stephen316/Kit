# Plain text and base64 duplicate model context

The source reader originally returned both `text` and base64 `content` for every
UTF-8 page. Base64 preserved bytes but repeated source data in the model's tool
history; small pages also required many successive model/tool turns.

[Hosted receipts](../../../Changes/Review/Runtime/ReviewContextAudit.json) show seventy
reads for one review. Exact bytes still matter, but text can preserve them through
validated UTF-8 boundaries and independent source hashes without a second encoding.
Return UTF-8 text once for text blobs and base64 only for binary blobs. Keep exact
range receipts and require full coverage before approval. Do not confuse serialized
byte savings with measured provider-token or subscription savings.
