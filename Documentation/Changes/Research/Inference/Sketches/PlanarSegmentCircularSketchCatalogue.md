# Planar sketch and pattern qualification

The qualification catalogue admits the written `sketch-planar`, `sk-segment`, and `sk-circular-pattern` recipes. The planar triangle has driving base and height dimensions; its written base edit changes 30 mm to 40 mm. Equal segmentation uses the native sketch-segment operation to produce three segments. The circular pattern uses the native sketch pattern operation on a 4 mm diameter seed.

Reopened inspection compares the triangle and segment endpoints, six circle centers and radii, region counts and analytical areas. It also requires the circular pattern relation to cover each circle, and retains existing full-constraint and owned-dimension checks. Mismatches remain held. These qualification builders are not production CAD support.

The complete capture program compiled offline against the installed interop assembly. An offline process compiled all three recipes, checked entity counts and analytical areas, checked the triangle's edited area, and rejected changed geometry. No vendor application was run; native creation, constraint behavior, pattern operands, editing, and reopening remain unverified.
