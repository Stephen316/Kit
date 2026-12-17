# Sketch equal segmentation type

The native equal-segment method can create points or split sketch segments, selected by its first argument. The [native enumeration](https://help.solidworks.com/2024/english/api/swconst/SolidWorks.Interop.swconst~SolidWorks.Interop.swconst.swSketchSegmentType_e.html) assigns 1 to points and 2 to sketch segments. The written segment recipe requests three actual segments with type 2 and checks the resulting endpoints independently. Native behavior still requires controlled capture verification.
