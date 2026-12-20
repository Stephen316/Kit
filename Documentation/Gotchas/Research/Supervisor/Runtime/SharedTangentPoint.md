# Shared tangent point

A tangent line and arc can meet without a separate coincidence row. In all seven
readings of tangent-arc in batch `8759224abca884e6`, the shared point appeared once
in the point inventory. Both segments also carried the same numeric segment ID
despite having different types. Counting type 9 rows falsely rejected the join,
and comparing segment IDs alone could miss a substituted operand.

Compare the segment type and ID together within the sketch. Resolve each endpoint
through the point inventory. Require the exact coincidence operands when the two
points are distinct. Coordinates alone cannot establish identity.
