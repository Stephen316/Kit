# Delete and fill face qualification

The qualification catalogue admits the written `delete-face` and `delete-fill-face` recipes. Both select the block's original top face and invoke the native Delete Face feature; the first requests deletion without patching and the second requests fill. Reopened inspection checks the native mode and original face identity, plane, area and normal.

The delete-only result must be one surface body with five planar faces, twelve edges, four boundary edges and the expected surface area and bounds. The fill result must be a closed six-face solid with the original box mass, center and bounds. These are qualification tools and do not establish production CAD support.

The full capture program compiled offline against the installed interop assembly. Four shared process-level suite cases passed without starting the native application. Synthetic delete and fill receipts were accepted; changed source identity, topology and feature mode were rejected. Native feature creation, open-edge representation and reopening remain unverified and require controlled capture.
