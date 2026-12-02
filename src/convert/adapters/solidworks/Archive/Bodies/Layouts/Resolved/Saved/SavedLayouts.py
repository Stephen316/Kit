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
from convert.adapters.solidworks.Archive.Bodies.Layouts.Resolved.Saved.SavedAnchor import (
    KSavedAnchor,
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

# saved archives admit the linked records required for their feature graph
KSavedLayouts = MappingProxyType(
    {
        **KSavedAnchor,
        **KSavedAuxFields,
        **KSavedCurves,
        **KSavedDimFields,
        **KSavedPickFields,
        **KSavedRefFields,
        **KFileRefFields,
        "moPMarkRecord_c": KPartLayouts["moPMarkRecord_c"],
        "su_CDWordArray": KContainerFields["su_CDWordArray"],
    }
)

# only schema versions measured on this saved source path are admitted
KSavedSchemas = MappingProxyType(
    {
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
        "moSkDimHandleRadial_c": (1,),
        "moSketchChain_c": (1,),
        "moSketchExtRef_w": (1,),
        "moSketchRegion_c": (1,),
        "sgArcHandle": (1,),
        "sgCircleDim": (1,),
        "sgEntHandle": (1,),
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
