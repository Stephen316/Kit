from xml.etree.ElementTree import Element

from convert.adapters.solidworks.Archive.Header.NativeHeader import NativeHeader
from convert.adapters.solidworks.Core.TypedResolved.NativeLink import NativeLink
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.Features.FeatureNodes import (
    KFeatureNs,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.IndexIdentity import (
    IndexIdentity,
)
from convert.adapters.solidworks.Core.Writing.SavedPart.Indices.ReadIndexXml import (
    ReadIndexXml,
)


# a missing or ambiguous saved file or model node cannot supply document identity
def ReadIndexLabel(RootValue: Element, Parent: str, Child: str, KeyName: str) -> str:
    Nodes = RootValue.findall(f"{{{KFeatureNs}}}{Parent}/{{{KFeatureNs}}}{Child}")
    if len(Nodes) != 1:
        raise ValueError("the saved feature index requires one file and model")
    TextValue = Nodes[0].get(KeyName, "")
    if not TextValue or "\0" in TextValue:
        raise ValueError("the saved feature index lacks its file or model name")
    return TextValue


# indexed document clocks and reference names must come from the actual typed native header
def ReadIndexIdent(BlobValue: bytes, LinkValue: NativeLink) -> IndexIdentity:
    RootValue = ReadIndexXml(BlobValue)
    Fields = LinkValue.ConfigValue.HeaderValue.FieldsValue
    Header = Fields.get("header")
    Created, Updated, Stamp = Fields.get("f70"), Fields.get("f48"), Fields.get("f40")
    if (
        not isinstance(Header, NativeHeader)
        or Header.SelfFile.ConfigValue != "Default"
        or not Header.SelfFile.NameValue
        or type(Created) is not int
        or type(Updated) is not int
        or type(Stamp) is not int
        or not 0 < Created <= Updated <= 0xFFFFFFFF
        or not 0 <= Stamp <= 0xFFFFFFFF
    ):
        raise ValueError("the saved feature index lacks its ordinary header identity")
    return IndexIdentity(
        Created,
        Updated,
        Stamp,
        ReadIndexLabel(RootValue, "swHeader", "swFile", "swPath"),
        ReadIndexLabel(RootValue, "swModelList", "swModel", "swName"),
        Header.SelfFile.NameValue,
        Header.SelfFile.ConfigValue,
    )
