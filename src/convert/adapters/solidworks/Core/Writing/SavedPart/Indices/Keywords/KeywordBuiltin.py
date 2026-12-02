from collections.abc import Mapping
from xml.etree.ElementTree import Element, SubElement

from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName

# the saved keyword format assigns declared kinds to standard native tree identities
KBuiltinKinds = (
    (1, "Annotations"),
    (10, "Surface Bodies"),
    (11, "SOLIDWORKS Materials"),
    (12, "Ambient"),
    (13, "Directional"),
    (14, "Directional"),
    (15, "Directional"),
    (16, "Equations"),
    (17, "Notes"),
    (18, "Notes"),
    (19, "Exploded Views"),
    (2, "Plane"),
    (21, "Markups"),
    (22, "Sensors"),
    (23, "Favorites"),
    (24, "History"),
    (25, "Selection Sets"),
    (3, "Plane"),
    (4, "Plane"),
    (6, "Lights and Cameras"),
    (7, "Design Binder"),
    (8, "Comments"),
    (9, "Solid Bodies"),
)

# the format emits fixed presentation entries which have no regular feature root
KSystemNames = {
    12: "Ambient",
    13: "Directional1",
    14: "Directional2",
    15: "Directional3",
    17: "Notes",
    18: "Notes1___EndTag___",
    19: "",
}


# resolve named standard feature roots and construct the separate presentation entries
def AddBuiltinRows(RootValue: Element, Features: Mapping[int, ArchiveNode]) -> None:
    for IdValue, KindValue in KBuiltinKinds:
        if IdValue in KSystemNames:
            NameValue = KSystemNames[IdValue]
        else:
            NodeValue = Features.get(IdValue)
            if NodeValue is None:
                raise ValueError(
                    "the saved keyword index lacks a required standard feature root"
                )
            NameValue = ReadNativeName(NodeValue)
        _ = SubElement(
            RootValue,
            "Feature",
            {
                "id": str(IdValue),
                "Name": NameValue,
                "Type": KindValue,
            },
        )
