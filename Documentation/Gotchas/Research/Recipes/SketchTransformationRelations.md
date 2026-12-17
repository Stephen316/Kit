# Sketch transformation relations

A caller might expect scaling or copying sketch entities to preserve every existing constraint. SOLIDWORKS documents that [ScaleOrCopy](https://help.solidworks.com/2024/english/api/sldworksapi/SolidWorks.Interop.sldworks~SolidWorks.Interop.sldworks.IModelDocExtension~ScaleOrCopy.html) may break relations, including relations created by offset or conversion.

For capture, compare the actual post-operation relations and geometry after reopening; do not infer retained constraint ownership from the input sketch. The seedless fixed-geometry cases apply their final constraints only after performing the transformation.
