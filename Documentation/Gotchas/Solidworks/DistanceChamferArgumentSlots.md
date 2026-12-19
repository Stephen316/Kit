# Distance-distance chamfer arguments and readback

The `InsertFeatureChamfer` parameter table lists the first two vertex-distance
slots for distance-distance chamfers. In g2 batch `b11586c261f71685`, forwarding
3 mm through Width and 2 mm through OtherDist produced native edge distances
of 3 mm and 2 mm, in that order. Batch `dc48d0c5e07a895e` reports the reversed
distance order and fails the geometry check.

Retain the measured edge argument order and check both native distances.
Use the three vertex-distance slots for the vertex mode.

[InsertFeatureChamfer documentation](https://help.solidworks.com/2026/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IFeatureManager~InsertFeatureChamfer.html)
