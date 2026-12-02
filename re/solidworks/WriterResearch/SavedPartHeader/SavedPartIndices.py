"""Generate the part's feature, keyword and body indices through their typed owners."""

from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_EVEN
from xml.etree.ElementTree import fromstring, tostring

from ContentManager import CONTENT_MANAGER, ContentState, EncodeContentManager, ReadContentManager
from PartFeatureIndex import EncodeFeatures, KDeclaration, KFeatureNs, KFeaturesXml, PartIndex
from PartKeywords import DisplayDimension, KBuiltinEntries, KKeywordPrefix, KKeywordsXml
from PartManifests import EncodeXml
from SavedLineResolved import proven_depth
from SavedUnitState import capture_saved_unit_state
from convert.adapters.solidworks.Core.TypedResolved.IndexFeatures import IndexFeatures
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.ReadExtrude import ReadExtrude
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName


@dataclass(frozen=True)
class SavedIndices:
    part: PartIndex
    content: ContentState
    sketch: tuple[int, str]
    boss: tuple[int, str]
    depth: tuple[str, Decimal]


def xml_value(payload):
    if b"<!" in payload or len(payload) > 1024 * 1024:
        raise ValueError("the saved part index has unsupported XML framing")
    return fromstring(payload)


def read_feature_index(data, link):
    root = xml_value(data)
    saved, = root.find(f"{{{KFeatureNs}}}swHeader")
    model, = root.find(f"{{{KFeatureNs}}}swModelList")
    config, = root.find(f"{{{KFeatureNs}}}swConfigurationList")
    fields = link.ConfigValue.HeaderValue.FieldsValue
    state = PartIndex(
        fields["f70"], saved.attrib["swPath"], model.attrib["swName"], fields["f40"],
        fields["header"].SelfFile.NameValue,
    )
    if (config.attrib["swReference"] != state.DocumentReference
            or tostring(root) != tostring(xml_value(EncodeFeatures(19000, state)))):
        raise ValueError("the saved feature index differs from its single linked configuration")
    return state


def capture_saved_indices(archive, link):
    part = read_feature_index(archive.require(KFeaturesXml), link)
    content = ReadContentManager(19000, archive.require(CONTENT_MANAGER))
    fields = link.ConfigValue.HeaderValue.FieldsValue
    features = IndexFeatures(link)
    profile, boss = link.ResolvedValue.RootsValue[-2:]
    owner = ReadExtrude(link, boss, features)
    atom, = boss.FieldsValue["f528"]["items"]
    atom_fields = atom["o"].FieldsValue
    if (content.Body is None or content.Body.AtomId != atom_fields["f140"]
            or content.Body.Name != ReadNativeName(boss)
            or content.Body.Visible != (atom_fields["f170"] == 0)
            or content.ConfigName != fields["header"].SelfFile.ConfigValue
            or (content.Clock.Created, content.Clock.Updated, content.Clock.UpdateStamp)
            != (fields["f70"], fields["f48"], fields["f40"])):
        raise ValueError("the saved content index differs from the actual body and configuration owner")
    precision = dict(capture_saved_unit_state(link.ConfigValue).document.rows[0].scalars)["f0c"]
    if type(precision) is not int or not 0 <= precision <= 8:
        raise ValueError("the display index lacks an ordinary saved decimal precision")
    depth = Decimal(str(proven_depth(link))) * 1000
    display = depth.quantize(Decimal(1).scaleb(-precision), rounding=ROUND_HALF_EVEN)
    state = SavedIndices(part, content, (NativeNodeId(profile), ReadNativeName(profile)),
        (NativeNodeId(boss), ReadNativeName(boss)), (owner.DepthValue.DepthValue.name, display))
    saved = archive.require(KKeywordsXml)
    if not saved.startswith(KKeywordPrefix) or tostring(xml_value(saved[1:])) != tostring(
            xml_value(encode_line_keywords(state)[1:])):
        raise ValueError("the saved keyword index differs from the typed profile, driving depth and configuration")
    return state


def encode_line_keywords(state):
    config = state.content.ConfigName
    entries = [
        ("Configuration", {"id": "0", "Name": config, "Type": "ConfigurationManager",
                           "Material": state.content.MaterialName}, None),
        ("Extrusion", {"id": str(state.boss[0]), "Name": state.boss[1], "Type": "Boss-Extrude"},
         (DisplayDimension(*state.depth),)),
    ]
    entries.extend(("Feature", {"id": str(slot), "Name": name, "Type": kind}, None)
                   for slot, name, kind in KBuiltinEntries)
    entries.extend((
        ("Sketch", {"id": str(state.sketch[0]), "Name": state.sketch[1], "Dissectable": "true"}, None),
        ("Sketch", {"id": "5", "Name": "Origin", "Type": "Origin"}, None),
    ))
    return KKeywordPrefix + EncodeXml(KDeclaration, "Keywords",
        {"id": str(state.part.CreatedSeconds), "Name": state.part.DocumentReference}, entries)


def emit_saved_indices(state):
    return {KFeaturesXml: EncodeFeatures(19000, state.part), KKeywordsXml: encode_line_keywords(state),
            CONTENT_MANAGER: EncodeContentManager(19000, state.content)}
