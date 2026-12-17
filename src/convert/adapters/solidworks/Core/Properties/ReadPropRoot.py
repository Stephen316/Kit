from re import search as FindPattern
from xml.etree.ElementTree import Element

from convert.adapters.base.SafeParsing import ParseUntrusted


# the compatible utf8 profile must expose declarations to the shared doctype guard before xml interpretation
def ReadPropRoot(BufferValue: bytes) -> Element:
    TextValue = BufferValue.decode("utf-8-sig")
    if "\x00" in TextValue:
        raise ValueError("part property xml requires the compatible utf8 encoding")
    EncodingPattern = r"""^\s*<\?xml\b[^?]*\bencoding\s*=\s*["']([^"']+)["']"""
    EncodingMatch = FindPattern(EncodingPattern, TextValue)
    if EncodingMatch is not None and EncodingMatch.group(1).casefold() not in (
        "utf-8",
        "utf8",
    ):
        raise ValueError("part property xml has an unsupported encoding declaration")
    RootValue = ParseUntrusted(TextValue)
    for ItemValue in RootValue.iter():
        TailText = (ItemValue.tail or "").strip()
        if TailText:
            raise ValueError("part property xml contains unqualified mixed text")
        HasChildren = ItemValue is RootValue or len(ItemValue) != 0
        if HasChildren and (ItemValue.text or "").strip():
            raise ValueError("part property xml contains unqualified mixed text")
    return RootValue
