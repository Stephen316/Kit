# Latest checks can retain an older cancelled aggregate

On fixture head `be50a9f8c90c19ee52e45604c417bfae8b4b46d9`, GitHub returned cancelled aggregate check `141325878799` alongside successful replacement `141326000360` even with `filter=latest`.
The list retained an older check suite, while the primary approval gate correctly selected the newer verified aggregate.
Scanning every returned row made that old cancellation block a complete 4/5 review.

Carry the primary gate's verified aggregate identity into its secondary completeness scan.
Skip only older aggregate identities, reject a newer identity that makes the selection stale, and retain every other native CI requirement.
The [real-service receipt](../../../Changes/Review/SupersededCiReceiptEvidence.json) preserves the observed checks, before-and-after results and immutable CI evidence.
