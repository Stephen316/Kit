# Generated proof can reclaim space after collection

An oversized generated output can retain a bounded patch even when its full snapshots require reconstruction.
Collection-time admission counts that patch before trusted reconstruction replaces the output with a receipt.
A later source can therefore be discarded even when the final verified context would fit.

Retain collected snapshots until generated coverage is applied.
Perform irreversible omission only after final metadata and redundant patches are considered.
Recompute related-source allowance from an empty related-context envelope on every fitting pass.
Keep unsupported reconstruction partial and preserve the encoded limit.

The [repair entry](../../../Changes/Review/CompleteSourceBudget.md#deferred-source-omission) records the real-process scenario and verification limits.
