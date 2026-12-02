from xml.etree.ElementTree import Element

from convert.adapters.solidworks.Core.Native import EncodeNativeXml
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Features.FeatureNodes import (
    AddConfigNode,
    AddFileModel,
    KFeatureNs,
    KIndexDecl,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.IndexIdentity import (
    IndexIdentity,
)


# the feature index is rebuilt from the ordinary saved document identity
def BuildFeatureIdx(PartValue: IndexIdentity) -> bytes:
    RootValue = Element(
        "swSolidWorks",
        {
            "xmlns": KFeatureNs,
            "swObjCount": "3",
            "swVersion": "19000",
        },
    )
    AddFileModel(RootValue, PartValue)
    AddConfigNode(RootValue, PartValue)
    return KIndexDecl + EncodeNativeXml(RootValue).replace(b" />", b"/>") + b"\r\n"
