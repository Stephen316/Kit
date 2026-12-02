# An annular sketch can save empty trim caches

D19 owns two concentric chains and a valid annular solid, while its
saved sketch region and profile trim caches are empty. The native
single-circle and disjoint controls use the same empty framing.
The saved kernel cap loops still carry opposite outer and hole
traversal.

Use the actual contour chains and their sketch members to recover the
editable profile. Use the typed active body to inspect cap sense.
Populate generated region or trim cache records only after a native
selection independently establishes their ownership.

[Three-source verification](../../../../../Changes/Research/Encoder/Promotion/SolidworksEmptyAnnularCaches.md)
