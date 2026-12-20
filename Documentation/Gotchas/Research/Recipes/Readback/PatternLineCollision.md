# A pattern circle and a construction line can share a local ID

In the retained linear pattern training capture beginning `20cf49af7850`,
the first circle and the spacing line both used `[0, 1]`. A set of bare
IDs therefore appeared to cover the line even when type 57 related only
circles. The previous checker accepted a line operand in place of the seed.

Check the relation's ordered entity types, each operand's segment type
and the circle's local ID within the observed sketch. The two enum domains
differ. The installed interop reports `swSketchRelationEntityType_Arc` as
4 and `swSketchARC` as 1. Keep the line in the geometry checks. Local
matches cannot identify the owner of an external reference.
