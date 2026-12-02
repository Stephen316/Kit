from xml.etree.ElementTree import Element, SubElement

from convert.adapters.solidworks.Archive.Construction.Metadata.Properties.PropertyNames import (
    KSummaryNamespaces,
)
from convert.adapters.solidworks.Container.Container import SldprtArchive
from convert.adapters.solidworks.Core.Properties.ReadSummarySave import ReadSummarySave
from convert.adapters.solidworks.Core.Writing.SavedPart.Metadata.NativeXml import (
    EmitNativeXml,
    KOfficeNs,
    KVariantNs,
)

# the independent user clocks and modifier have their normal core document owner
KCoreXml = "docProps/core.xml"

# the extended properties section owns the native application presentation
KApplicationXml = "docProps/app.xml"

# fixed ordinary extended metadata comes from the independently established native defaults
KAppFields = (
    ("Template", "Normal.dotm"),
    ("TotalTime", "1526"),
    ("Application", "SOLIDWORKS"),
    ("DocSecurity", "0"),
    ("Company", "Dassault Syst\u00e8mes SolidWorks Corporation"),
    ("LinksUpToDate", "false"),
    ("SharedDoc", "false"),
    ("HyperlinksChanged", "false"),
    ("AppVersion", "23.0000"),
)


# author and timestamps are parsed through the ordinary strict native property grammar
def BuildSummaries(Archive: SldprtArchive) -> tuple[dict[str, bytes], str]:
    SaveFields = ReadSummarySave(Archive.require(KCoreXml))
    if SaveFields is None or not SaveFields["last_modified_by"]:
        raise ValueError("the saved part requires a supported core property owner")
    AppRoot = Element(
        "Properties",
        {"xmlns": KOfficeNs + "/extended-properties", "xmlns:vt": KVariantNs},
    )
    for TagName, TextValue in KAppFields:
        setattr(SubElement(AppRoot, TagName), "text", TextValue)
    CoreRoot = Element("cp:coreProperties", KSummaryNamespaces.copy())
    setattr(
        SubElement(CoreRoot, "dc:lastModifiedBy"),
        "text",
        SaveFields["last_modified_by"],
    )
    setattr(SubElement(CoreRoot, "dcterms:created"), "text", SaveFields["created_utc"])
    setattr(
        SubElement(CoreRoot, "dcterms:modified"), "text", SaveFields["modified_utc"]
    )
    return {
        KApplicationXml: EmitNativeXml(AppRoot),
        KCoreXml: EmitNativeXml(CoreRoot),
    }, SaveFields["last_modified_by"]
