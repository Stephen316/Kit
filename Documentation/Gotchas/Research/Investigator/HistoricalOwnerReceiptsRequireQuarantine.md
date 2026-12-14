# Historical owner receipts require quarantine

## Expectation

A valid HMAC can appear to qualify an old receipt after its producer receives a source repair.

## Observed behavior

Historical owner-trace receipts precede a repair to PE-class handle provenance.
Their signatures authenticate the original bytes and source context, including incorrect provenance.
Earlier structured xrefs also lack the later `data` type field.
Windows source bytes can differ from their Git objects through CRLF normalization.

## Workaround

Retain the original signatures, state and files unchanged.
Pin both the repaired Git revision and exact working source bytes.
Quarantine receipts whose complete historical source manifest differs from the repaired pins.
Authenticate structured dossiers independently before projecting compatible field facets.
Exclude untyped historical xrefs and report their missing qualification.
Do not infer data-reference status or call old receipts repaired evidence.

The [operator boundary](../../../Changes/Research/Investigator/RetainedOwnerEvidence.md) records the contracts and verification limits.
