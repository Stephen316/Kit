# Delete and copy body catalogue

The SOLIDWORKS qualification catalogue compiles the written `delete-body` and `copy-body` recipes with separately pinned recipe and seed rows. The delete case creates the written overlapping two-body seed and deletes the uniquely measured BodyB through a typed delete-body feature. The copy case creates the written driving-dimension block seed and makes one native copy translated 30 millimetres along Y.

Reopen checks require a healthy native feature and its source dependency. Delete readback must name and measure BodyB, retain delete rather than keep mode, and produce the original BodyA geometry. Copy readback must retain the native copy flag, source identity and translation, with two independently measured 8,000 cubic millimetre bodies at the expected locations. Both programs are bounded to the XY positive baseline.

The configured capture C# sources compiled against the installed SOLIDWORKS interop assembly without launching SOLIDWORKS. Offline recipe compilation checked expected counts, volumes, centres, bounds and unsupported-option refusals. Synthetic process receipts exercised the gate and rejected changed native modes and result volumes; they are not native evidence. Native creation, source selection, saved feature and reopened results remain unverified and mismatches must hold capture. No native acceptance is claimed.

The written `keep-body` recipe remains held because the cut API cannot express its bodies-to-keep dialog selection. See [the cut keep-bodies gotcha](../../../../Gotchas/Research/Recipes/Authoring/CutBodiesToKeepApi.md).
