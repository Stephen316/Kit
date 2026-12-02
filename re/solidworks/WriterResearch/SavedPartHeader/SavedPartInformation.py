"""Re-encode the scoped saved document information model using its native XML schema."""

from dataclasses import dataclass
from xml.etree.ElementTree import fromstring, tostring

from PartInformation import EncodeInformation, KInfoNames, KInfoNs, KInfoXml
from PartSimpleProperties import KVTypes


@dataclass(frozen=True)
class SavedInformation:
    values: tuple[tuple[str, str | int], ...]


def capture_saved_information(archive, indices, metadata):
    payload = archive.require(KInfoXml)
    if len(payload) > 1024 * 1024 or b"<!" in payload:
        raise ValueError("saved part information has unsupported XML framing")
    root = fromstring(payload)
    section, = root
    if root.tag != f"{{{KInfoNs}}}Properties" or section.tag != "propertySection":
        raise ValueError("saved part information lacks its standalone property section")
    values = {}
    for prop in section.findall("property"):
        name = prop.attrib["name"]
        if prop.attrib["pid"] == "1":
            continue
        scalar, = prop
        if name in values or name not in KInfoNames or len(scalar) or scalar.attrib:
            raise ValueError("saved part information contains an unclassified property")
        if scalar.tag == f"{{{KVTypes}}}i4":
            number = int(scalar.text)
            values[name] = number
        elif scalar.tag == f"{{{KVTypes}}}lpstr":
            values[name] = scalar.text or ""
        else:
            raise ValueError("saved part information contains an unsupported scalar")
    if (values.get("SW-Configuration Name") != indices.content.ConfigName
            or values.get("SW-Last Saved By") != metadata.core.LastModifiedBy
            or values.get("SW-HasDesignTable") != 0
            or values.get("V_WorldOrientation") != 1):
        raise ValueError("the saved information conflicts with its document or configuration owners")
    state = SavedInformation(tuple(values.items()))
    if tostring(root) != tostring(fromstring(emit_saved_information(state))):
        raise ValueError("the saved part information has unclassified aliases or presentation values")
    return state


def emit_saved_information(state):
    return EncodeInformation(19000, dict(state.values))
