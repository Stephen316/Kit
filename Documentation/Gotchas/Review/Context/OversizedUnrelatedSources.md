# Oversized unrelated sources

A full repository inventory can contain artifacts larger than the trusted reader capacity even when the proposed change is small. Eagerly reading every artifact made such unrelated content abort review preparation.

Inspect object sizes before content loading and prioritize required sources. Keep oversized or storage-limited context explicitly unavailable in the immutable inventory and reference report. A required unavailable source makes input incomplete and cannot pass coverage validation. Unrelated unavailable context does not by itself prevent assessment of supplied sources; the reviewer must report incomplete coverage if that context is necessary.

The real-process regression includes a 134,217,729-byte tracked blob, successful unrelated review preparation, refused reads, incomplete required-source input and rejection of a fabricated oversized read receipt.
