from builtins import setattr as SetAttrValue
from collections.abc import Mapping
from xml.etree.ElementTree import Element, SubElement

from convert.adapters.solidworks.Archive.Construction.Metadata.FrameKeywords import (
    FrameKeywords,
)
from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Content.ContentIndex import (
    ContentIndex,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.IndexIdentity import (
    IndexIdentity,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Keywords.KeywordBuiltin import (
    AddBuiltinRows,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Keywords.KeywordPlan import (
    KeywordPlan,
)


# the extrusion keyword carries its owned parameter label and rounded display value
def AddKeywordBoss(RootValue: Element, PlanValue: KeywordPlan) -> None:
    BossValue = SubElement(
        RootValue,
        "Extrusion",
        {
            "id": str(PlanValue.BossValue[1]),
            "Name": PlanValue.BossValue[0],
            "Type": "Boss-Extrude",
        },
    )
    Display = format(PlanValue.Display, "f")
    if "." in Display:
        Display = Display.rstrip("0").rstrip(".")
    SetAttrValue(
        SubElement(BossValue, "Dimension", {"Name": PlanValue.Depth[0]}),
        "text",
        Display,
    )


# the native keyword order puts the blind boss before standard rows and the owned sketch after them
def BuildKeywordIdx(
    PartValue: IndexIdentity,
    Content: ContentIndex,
    PlanValue: KeywordPlan,
    Features: Mapping[int, ArchiveNode],
) -> bytes:
    RootValue = Element(
        "Keywords", {"id": str(PartValue.Created), "Name": PartValue.DocName}
    )
    _ = SubElement(
        RootValue,
        "Configuration",
        {
            "id": "0",
            "Name": PartValue.ConfigName,
            "Type": "ConfigurationManager",
            "Material": Content.MaterialName,
        },
    )
    AddKeywordBoss(RootValue, PlanValue)
    AddBuiltinRows(RootValue, Features)
    Origin = Features.get(5)
    if Origin is None:
        raise ValueError("the saved keyword index lacks its origin")
    _ = SubElement(
        RootValue,
        "Sketch",
        {
            "id": str(PlanValue.Profile[1]),
            "Name": PlanValue.Profile[0],
            "Dissectable": "true",
        },
    )
    _ = SubElement(
        RootValue,
        "Sketch",
        {
            "id": "5",
            "Name": ReadNativeName(Origin),
            "Type": "Origin",
        },
    )
    return FrameKeywords(RootValue, True)
