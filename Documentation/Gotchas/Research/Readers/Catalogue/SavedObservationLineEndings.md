# Saved observation text can have different checkout line endings

The retained Run01 observation manifest pins the original CRLF bytes. A checkout using LF produces a 31,896-byte JSON file in place of the 33,331-byte capture. The JSON parses either way, but only the original bytes match the evidence digest.

The saved-part qualification fixture checks the original hash first. For LF-only text it can reconstruct CRLF, then requires both the original byte count and SHA-256. A changed observation fails verification. The live catalogue still verifies its sealed bytes directly.
