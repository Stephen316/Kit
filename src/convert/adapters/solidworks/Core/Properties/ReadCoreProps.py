from convert.adapters.solidworks.Core.Properties.ReadPropRoot import ReadPropRoot
from convert.adapters.solidworks.Archive.Construction.Metadata.Properties.CheckPropText import (
    CheckPropText,
)
from convert.adapters.solidworks.Archive.Construction.Metadata.Properties.PropertyNames import (
    KSummaryNamespaces,
    KSummaryTags,
)


# authored summary fields must remain distinct from native save author and timestamp provenance
def ReadCoreProps(BufferValue: bytes) -> dict[str, str]:
    RootValue = ReadPropRoot(BufferValue)
    CoreTag = "{" + KSummaryNamespaces["xmlns:cp"] + "}coreProperties"
    if RootValue.tag != CoreTag or RootValue.attrib:
        raise ValueError("part summary has an unsupported root or attributes")
    Prefix = "{" + KSummaryNamespaces["xmlns:dc"] + "}"
    AuthoredTags = {Prefix + Value: Field for Field, Value in KSummaryTags.items()}
    SaveTags = {
        "{" + KSummaryNamespaces["xmlns:dc"] + "}lastModifiedBy",
        "{" + KSummaryNamespaces["xmlns:dcterms"] + "}created",
        "{" + KSummaryNamespaces["xmlns:dcterms"] + "}modified",
    }
    SeenTags: set[str] = set()
    ResultValue: dict[str, str] = {}
    for ItemValue in RootValue:
        if ItemValue.tag in SeenTags or len(ItemValue) or ItemValue.attrib:
            raise ValueError("part summary contains duplicate or structured values")
        SeenTags.add(ItemValue.tag)
        if ItemValue.tag in AuthoredTags:
            TextValue = CheckPropText(ItemValue.text or "")
            ResultValue[AuthoredTags[ItemValue.tag]] = TextValue
        elif ItemValue.tag not in SaveTags:
            raise ValueError("part summary contains an unqualified field")
    return ResultValue
