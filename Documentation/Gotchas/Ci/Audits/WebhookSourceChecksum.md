# Webhook source checksums can resemble credentials

The deployment receipt stores public source digests for revision comparison.
Gitleaks `8.30.1` reported `generic-api-key` when the digest followed the filename `ReadToken.py` as a JSON key.
The reported value equals SHA-256 of that public file at `5414982f2d7171f7cecfd9d5c716376dfd7c8a55`.
It is integrity metadata, not a credential.

Store new receipt entries as separate `Path` and `Sha256` fields.
Changing the current format does not remove historical content from a full-history audit.
The existing classification policy therefore identifies the exact public historical value, anchored evidence path and detector rule.
It does not accept arbitrary hexadecimal values or exclude the evidence file.

Real Gitleaks controls accept the proved value at that path.
They reject an unknown value there and the same value at another path.
The queue workflow repeats those controls before its unchanged full-history audit.

See [the repair and verification limits](../../../Changes/Review/SecurityAuditRepair.md).
