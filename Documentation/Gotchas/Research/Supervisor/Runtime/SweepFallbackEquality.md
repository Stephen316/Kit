# A sweep fallback can hide a segment comparison

The cut sweep in batch `698c0012e28597d4` reported three zeros for both
profile and path after rebuild. The first two comparisons cover the
feature and sketch. The third may record a fallback curve result in
place of the segment result. A zero there does not establish that the
segment comparison also returned zero.

Inspect the separate segment and curve arrays before diagnosing source
ownership. Preserve selection access, rebuild, identity and geometry checks.
Earlier combined arrays cannot recover the missing intermediate value.
