from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.SketchSchemas import (
    KSavedSketchSchemas,
)
from types import MappingProxyType

from convert.adapters.solidworks.Archive.Bodies.Layouts.Config.Part.PartLayouts import (
    KPartLayouts,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.ContainerFields import (
    KContainerFields,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.FileRefFields import (
    KFileRefFields,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.PointDistances.Fields import (
    KSavedPointDistances,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.SavedAnchor import (
    KSavedAnchor,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.PlaneSourceFields import (
    KSavedPlaneFields,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.PlaneSourceSchemas import (
    KSavedPlaneSchemas,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.SavedAuxFields import (
    KSavedAuxFields,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.SavedCurves import (
    KSavedCurves,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.SavedDimFields import (
    KSavedDimFields,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.SavedPickFields import (
    KSavedPickFields,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.SavedRefFields import (
    KSavedRefFields,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.ThinSchemas import (
    KThinSchemas,
)
from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

# saved archives admit the linked records required for their feature graph
KSavedLayouts = MappingProxyType(
    {
        **KSavedAnchor,
        **KSavedAuxFields,
        **KSavedCurves,
        **KSavedDimFields,
        **KSavedPickFields,
        **KSavedPlaneFields,
        **KSavedPointDistances,
        **KSavedRefFields,
        **KFileRefFields,
        "moExtruThin_c": (
            NativeField("Base", "moExtrusion_c"),
            NativeField("Node", "f868", "moThinSpec_c"),
            NativeField(
                "Array",
                "f860",
                "u16",
                BodyValue=(
                    NativeField("Scalar", "f00", "u32"),
                    NativeField("Scalar", "f04", "u32"),
                    NativeField("Scalar", "f08", "u32"),
                ),
                CountValue="n860",
            ),
        ),
        "moPMarkRecord_c": KPartLayouts["moPMarkRecord_c"],
        "moThinSpec_c": (
            NativeField("Node", "f08"),
            NativeField("Node", "f10"),
            NativeField("Scalar", "f2c", "i32"),
            NativeField("Scalar", "f30", "f64"),
            NativeField("Scalar", "f38", "f64"),
            NativeField("Scalar", "f28", "i32"),
            NativeField("Scalar", "f40", "i32"),
            NativeField("Node", "f48"),
            NativeField("Scalar", "f50", "i32"),
            NativeField("Scalar", "f54", "i32"),
        ),
        "su_CDWordArray": KContainerFields["su_CDWordArray"],
    }
)

# only schema versions measured on this saved source path are admitted
KSavedSchemas = MappingProxyType(
    {
        **KSavedSketchSchemas,
        **KThinSchemas,
        **KSavedPlaneSchemas,
        "moBBoxCenterData_c": (1,),
        "moCStringHandle_c": (1,),
        "moCompFeature_c": (1,),
        "moCompSketchEntHandle_c": (1,),
        "moDisplayRadialDim_c": (1,),
        "moEndFaceSurfIdRep_c": (1,),
        "moExtObject_c": (1,),
        "moFR_c": (1,),
        "moFaceRef_c": (1,),
        "moFromSktEntSurfIdRep_c": (1,),
        "moHistoryFeatItemData_c": (1,),
        "moPerBodyChooserData_c": (1,),
        "moPointBackedUpData_c": (1,),
        "moSegmLeftTrimEdgeIdRep_c": (1,),
        "moSegmRightTrimEdgeIdRep_c": (1,),
        "moSimpleSurfIdRep_c": (1,),
        "moSketchChain_c": (1,),
        "moSketchExtRef_w": (1,),
        "moSketchRegion_c": (1,),
        "sgExtEnt_c": (1,),
    }
)

# cached notes and historical marks retain a distinct saved owner
KSavedAuxTypes = MappingProxyType(
    {"moFtrFolder_c": (1,), "moNotesAreaFtrFolder_c": (1,), "moPMarkRecord_c": (1,)}
)

# saved radial displays and history resolve their own inherited slots
KSavedVirtuals = MappingProxyType(
    {
        ("moDisplayRadialDim_c", 2216): 0,
        ("moDisplayRadialDim_c", 2264): 1,
        ("moDisplayRadialDim_c", 2680): 1,
        ("moHistoryFeatItemData_c", 1208): "moNode_c.SerializeLWData",
        ("moHistoryFeatItemData_c", 1216): None,
        ("moNotesAreaFtrFolder_c", 1000): "moFeature_c.SerializeXmlData",
        ("moNotesAreaFtrFolder_c", 1016): True,
        ("moNotesAreaFtrFolder_c", 1208): "moConcept_c.SerializeLWData",
        ("moNotesAreaFtrFolder_c", 1216): "moConcept_c.SerializeResolvedData",
        ("moNotesAreaFtrFolder_c", 2624): True,
    }
)
