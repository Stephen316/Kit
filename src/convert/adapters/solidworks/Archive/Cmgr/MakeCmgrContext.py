from types import MappingProxyType

from convert.adapters.solidworks.Archive.Bodies.BodyContext import BodyContext
from convert.adapters.solidworks.Archive.Bodies.BodyUsage import BodyUsage
from convert.adapters.solidworks.Archive.Bodies.Layouts.Config.Part.PartLayouts import (
    KPartLayouts,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.Config.Part.PartSchemas import (
    KPartSchemas,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.ContainerFields import (
    KContainerFields,
)
from convert.adapters.solidworks.Archive.Bodies.Layouts.FileRefFields import (
    KFileRefFields,
)
from convert.adapters.solidworks.Archive.Bodies.NewBodyUsage import NewBodyUsage
from convert.adapters.solidworks.Archive.Cmgr.Layouts.LinkedAtomFields import (
    KLinkedAtomFields,
)
from convert.adapters.solidworks.Archive.Cmgr.ManagerFields import KManagerRecordRules

# manager and part configuration records use distinct section and feature dispatch
KManagerVirtuals = MappingProxyType(
    {
        ("moConfigurationMgr_c", 0x4B8): "moConcept_c.SerializeLWData",
        ("moConfigurationMgr_c", 0x4C0): None,
        ("moConfigurationMgr_c", 0x3F8): False,
        ("moConfigurationMgr_c", 0x3E8): None,
        ("moPartConfiguration_c", 0x4B8): "moConcept_c.SerializeLWData",
        ("moPartConfiguration_c", 0x4C0): None,
        ("moPartConfiguration_c", 0x3F8): True,
        ("moPartConfiguration_c", 0x3E8): "moFeature_c.SerializeXmlData",
    }
)


# manager admission retains its distinct registry while sharing ordinary version and evidence guards
def MakeCmgrContext(VersionValue: int, UsageValue: BodyUsage | None) -> BodyContext:
    return BodyContext(
        VersionValue,
        KPartLayouts
        | KManagerRecordRules
        | KFileRefFields
        | {
            "moLinkedAtomIdNode_c": KLinkedAtomFields,
            "su_CDWordArray": KContainerFields["su_CDWordArray"],
        },
        KManagerVirtuals,
        KPartSchemas
        | {
            "moConfigurationMgr_c": (1,),
            "moCustomPropertyList": (1,),
            "moCStringHandle_c": (1,),
            "moExtObject_c": (1,),
            "moLinkedAtomIdNode_c": (1,),
            "moPartConfiguration_c": (1,),
        },
        NewBodyUsage(VersionValue, UsageValue),
    )
