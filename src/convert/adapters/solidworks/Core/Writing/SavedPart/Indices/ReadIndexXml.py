from xml.etree.ElementTree import Element

from defusedxml.ElementTree import (
    ParseError,
    fromstring as ParseXml,
    tostring as DumpXml,
)


# native index xml must stay within the bounded declaration and element grammar
def ReadIndexXml(BlobValue: bytes) -> Element:
    if b"<!" in BlobValue or len(BlobValue) > 1024 * 1024:
        raise ValueError("the saved part index has unsupported XML framing")
    try:
        return ParseXml(
            BlobValue.decode("utf-8"),
            forbid_dtd=True,
            forbid_entities=True,
            forbid_external=True,
        )
    except (ParseError, UnicodeDecodeError) as Failure:
        raise ValueError("the saved part index contains invalid XML") from Failure


# every saved node and attribute must match the generated typed index tree
def CheckIndexXml(Saved: bytes, Generated: bytes, OwnerRole: str) -> None:
    if DumpXml(ReadIndexXml(Saved)) != DumpXml(ReadIndexXml(Generated)):
        raise ValueError(f"the saved {OwnerRole} index differs from its typed owners")
