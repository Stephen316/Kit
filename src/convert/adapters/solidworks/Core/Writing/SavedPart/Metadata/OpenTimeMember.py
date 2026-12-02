from xml.etree.ElementTree import Element, SubElement

from convert.adapters.solidworks.Core.Properties.ReadPropRoot import ReadPropRoot
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.NativeXml import (
    EmitNativeXml,
    KOfficeNs,
    KVariantNs,
)

# separate resolved and lightweight open clocks belong to the native timing member
KOpenTimeXml = "docProps/OpenTime.xml"

# time counters and their optional display are independent from the core modification date
KOpenCounterNames = ("count", "TotalFileOpenTime", "LWcount", "LWTotalFileOpenTime")

# version uses a distinct timing namespace and an unqualified counter body
KOpenNamespace = KOfficeNs + "/SolidworksOpenTime"


# an unopened document uses a total sentinel while an opened document has a measured duration
def CheckOpenTime(Count: int, Seconds: int) -> None:
    if (Count, Seconds) != (0, -1) and not (Count == 1 and 0 <= Seconds <= 0xFFFFFFFE):
        raise ValueError("the saved part has an unsupported open timing history")


# displayed timing must agree with the independently filed resolved counter
def ReadOpenTime(BufferValue: bytes) -> tuple[int, int, int, int, str | None]:
    RootValue = ReadPropRoot(BufferValue)
    Names = tuple(NodeValue.tag for NodeValue in RootValue)
    if RootValue.tag != f"{{{KOpenNamespace}}}Properties" or Names not in (
        KOpenCounterNames,
        (*KOpenCounterNames, "FileOpenTime"),
    ):
        raise ValueError("the saved part has an unsupported timing member")
    Count, Seconds, LightCount, LightSeconds = (
        int(NodeValue.text or "") for NodeValue in RootValue[:4]
    )
    CheckOpenTime(Count, Seconds)
    CheckOpenTime(LightCount, LightSeconds)
    Average = RootValue[4].text if len(Names) == 5 else None
    Minutes, Remainder = divmod(Seconds, 60)
    if LightSeconds > 0 or (
        len(Names) == 5
        and (Count != 1 or Seconds <= 0 or Average != f"{Minutes}:{Remainder:02}")
    ):
        raise ValueError("the saved part has an unsupported formatted open duration")
    return Count, Seconds, LightCount, LightSeconds, Average


# regenerate timing strings from typed counters in the dialect s established order
def BuildOpenTime(BufferValue: bytes) -> bytes:
    *Counters, Average = ReadOpenTime(BufferValue)
    RootValue = Element("Properties", {"xmlns": KOpenNamespace, "xmlns:vt": KVariantNs})
    for NameValue, Scalar in zip(KOpenCounterNames, Counters, strict=True):
        setattr(SubElement(RootValue, NameValue, xmlns=""), "text", str(Scalar))
    if Average is not None:
        setattr(SubElement(RootValue, "FileOpenTime", xmlns=""), "text", Average)
    return EmitNativeXml(RootValue)
