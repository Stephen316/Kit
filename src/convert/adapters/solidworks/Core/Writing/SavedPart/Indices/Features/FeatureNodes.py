from xml.etree.ElementTree import Element, SubElement

from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.IndexIdentity import (
    IndexIdentity,
)

# the ordinary feature list uses the native single part configuration namespace
KFeatureNs = "http://www.solidworks.com/sw2003/schema"

# both public indices use the native utf8 declaration and compact tags
KIndexDecl = b'<?xml version="1.0" encoding="UTF-8"?>\r\n'


# the file and model nodes allocate three local xml objects in their saved roles
def AddFileModel(RootValue: Element, PartValue: IndexIdentity) -> None:
    Header = SubElement(RootValue, "swHeader", {"swObjCount": "1"})
    _ = SubElement(
        Header,
        "swFile",
        {
            "id": "3",
            "swDocType": "PART",
            "swCreationTime": str(PartValue.Created),
            "swPath": PartValue.PartPath,
        },
    )
    Models = SubElement(RootValue, "swModelList", {"swObjCount": "1"})
    _ = SubElement(
        Models,
        "swModel",
        {
            "id": "2",
            "swName": PartValue.ModelName,
            "swConfigurationName": PartValue.ConfigName,
            "swConfigurationId": "0",
            "swLastModifiedStamp": str(PartValue.UpdateStamp),
            "swConfigurationFlags": "-2143288960",
            "swFileRef": "3",
        },
    )


# the active configuration links back to the same file model without external features
def AddConfigNode(RootValue: Element, PartValue: IndexIdentity) -> None:
    Configs = SubElement(RootValue, "swConfigurationList", {"swObjCount": "1"})
    _ = SubElement(
        Configs,
        "swConfiguration",
        {
            "id": "1",
            "swName": PartValue.ConfigName,
            "swID": "0",
            "swReference": PartValue.DocName,
            "swMostRecentConfiguration": "YES",
            "swConfigurationNeedsUpdate": "NO",
            "swDefeatureConfiguration": "NO",
            "swModelRef": "2",
        },
    )
    _ = SubElement(RootValue, "swExtFeatureList", {"swObjCount": "0"})
