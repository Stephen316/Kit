# JSON escaping can create false private paths

Expected: scanning serialized tool output applies the same path rules as scanning source text.

Observed: JSON inserts backslashes before newline escapes.
Ordinary Python control flow, such as `else:` followed by a newline, can then resemble a Windows drive prefix.
The final live source reads were rejected by this false positive.

Inspect actual string keys and values before transport.
Retain finite JSON serialization checks and bounded structural traversal.
Keep private-path, credential, and payload filtering on those actual strings.
Exercise source control flow and genuine private fixture data through the complete process boundary.
