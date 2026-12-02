from html import escape as EscapeXml
from xml.etree.ElementTree import Element

# the native package uses utf and windows line boundaries for standalone xml
KStandaloneXml = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'

# shared namespace roots keep emitted property names and relationship types coherent
KPackageNs = "http://schemas.openxmlformats.org/package/2006"

# office properties share the package s independent document namespace root
KOfficeNs = "http://schemas.openxmlformats.org/officeDocument/2006"

# property scalars declare the native variant namespace beside their owning root
KVariantNs = KOfficeNs + "/docPropsVTypes"


# native attributes preserve scalar whitespace and the original adaptive quote framing
def QuoteXmlText(Value: str) -> str:
    TextValue = (
        EscapeXml(Value, quote=False)
        .replace("\n", "&#10;")
        .replace("\r", "&#13;")
        .replace("\t", "&#9;")
    )
    if '"' in TextValue and "'" not in TextValue:
        return "'" + TextValue + "'"
    return '"' + TextValue.replace('"', "&quot;") + '"'


# typed nodes emit text and attributes without importing an xml parser or copying source bytes
def WriteXmlNode(NodeValue: Element, CompactTags: bool) -> str:
    StartValue = (
        "<"
        + NodeValue.tag
        + "".join(
            " " + KeyValue + "=" + QuoteXmlText(TextValue)
            for KeyValue, TextValue in NodeValue.attrib.items()
        )
    )
    if CompactTags and not NodeValue.text and len(NodeValue) == 0:
        return StartValue + "/>"
    return (
        StartValue
        + ">"
        + EscapeXml(NodeValue.text or "", quote=False)
        + "".join(WriteXmlNode(Child, CompactTags) for Child in NodeValue)
        + "</"
        + NodeValue.tag
        + ">"
    )


# metadata dialects retain their declaration and exact empty element framing
def EmitNativeXml(
    RootValue: Element, *, Standalone: bool = True, CompactTags: bool = True
) -> bytes:
    Declaration = KStandaloneXml if Standalone else '<?xml version="1.0"?>'
    return (
        Declaration + "\r\n" + WriteXmlNode(RootValue, CompactTags) + "\r\n"
    ).encode("utf-8", errors="xmlcharrefreplace")
