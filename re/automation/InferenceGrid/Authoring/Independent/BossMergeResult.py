# SPDX-License-Identifier: MIT
"""Read the authored Merge Result flag of a typed local SOLIDWORKS boss."""
from hashlib import sha256
from pathlib import Path
from struct import calcsize, error as StructError, unpack_from

from convert.adapters.solidworks import SldprtArchive
from convert.adapters.solidworks.Archive.Bodies.BodyUnsupported import BodyUnsupported
from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
from convert.adapters.solidworks.Container.Archive import ArchiveError, ContainerMo, ReadTag
from convert.adapters.solidworks.Container.Format import KitResolvedStream
from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
from convert.adapters.solidworks.Core.Native import DecodeNative, EndSpec, ParseClasses
from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
from convert.adapters.solidworks.Resolved.RectanglePart import ReadRectPart
from InferenceGrid.Authoring.Mirror.Decode import Node
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from UpToPlaneEnd import CONFIG, EndNode, GENERATION, OpenTypedPrefix, STREAM


BOSS_CLASSES = {"moExtrusion_c", "moExtruThin_c", "moICE_c"}


def FindSpec(archive, data, feature):
    start, stop, kind = feature.native_offset, feature.native_end, feature.class_name
    if kind == "moICE_c":
        classes = [item for item in ParseClasses(data) if item.name == kind
                   and item.offset + 6 + len(kind) == start]
        Require(len(classes) == 1, "unbound up-to-plane boss class")
        root, = classes
        candidate = EndSpec(data, start, stop)
        Require(candidate is not None and candidate.termination_code == 4,
                "unsupported merged boss end specification")
        end, _ = EndNode(archive, data, root.offset, candidate.offset, stop)
        return end
    reader, count, _ = OpenTypedPrefix(archive, data, stop)
    for _ in range(count):
        Require(reader.Cursor.GetRemaining() > 0, "extrusion end lies beyond the typed owner")
        node = ReadNodeMut(reader)
        if node is None or node.ClassValue.NameValue != kind or NativeNodeId(node) != feature.object_id:
            continue
        Require(node.StartOffset + ReadTag(data, node.StartOffset).size == start
                and node.EndOffset <= stop and ReadNativeName(node) == feature.name,
                "typed boss root differs from its native owner")
        return Node(node, kind)["f818"]
    raise ValueError("no matching typed boss root")


def MergeField(data, operation, feature, node):
    fields = Node(node, "moEndSpec_c")
    first, second = fields["f0c"], fields["f10"]
    single = fields["f08"]
    Require(operation.termination_code in (None, first)
            and operation.direction_code in (None, fields["f8c"]) and fields["f8c"] in (0, 1)
            and first in (0, 4, 6) and second == 0 and single in (0, 1)
            and (single == 1 or (first == 0 and fields["f20"] is not None))
            and feature.native_offset < node.StartOffset < node.EndOffset <= feature.native_end,
            "typed end does not match the boss scope")
    origin = fields["f140"]
    Node(origin, "moFromEndSpec_c")
    # Types 0, 4 and 6 have no between-field body-reference branch. The serializer
    # writes Merge, NormalCut and member 0x130 immediately before the start node.
    offset = origin.StartOffset - 12
    Require(node.StartOffset < offset < origin.StartOffset < origin.EndOffset <= node.EndOffset,
            "unbound Merge Result member")
    value = fields["f128"]
    Require(type(value) is int and value in (0, 1) and unpack_from("<i", data, offset)[0] == value,
            "invalid native Merge Result value")
    return SourceField(value, offset, node.StartOffset, node.EndOffset)


def SourceField(value, offset, start, end):
    return dict(value=bool(value), stream=STREAM, offset=offset, length=4, encoding="i32le",
                record_class="moEndSpec_c", field="f128", record_offset=start, record_end=end)


def OffsetStartField(archive, data, feature):
    part = ReadRectPart(archive.require(CONFIG), data, GENERATION,
                        HeaderData=archive.get(CONFIG + "-ModelHeader"))
    boss = part.Boss
    Require(boss is not None and boss["start_mode"] == 5
            and boss["native_feature_id"] == feature.object_id and boss["name"] == feature.name
            and boss["offset"] + ReadTag(data, boss["offset"]).size == feature.native_offset
            and boss["end"] <= feature.native_end, "no complete scoped offset boss")
    # The scoped rectangle reader closes this same end tail through its local
    # offset start. Merge follows the empty second display, arrays and draft fields.
    offset = boss["depth_display"]["end"] + calcsize("<HBHBHd6i2H4i2H")
    start = boss["end_specification"]["offset"]
    end = boss["end"] - calcsize("<di")
    Require(start < offset <= end - 4, "Merge Result escaped the offset boss end")
    value, = unpack_from("<i", data, offset)
    Require(value == 0, "scoped offset boss only proves a separate solid")
    return SourceField(value, offset, start, end)


def Extract(raw, owner_id):
    archive = SldprtArchive.from_bytes(raw)
    Require(archive.format_version == 4 and ContainerMo(archive.streams) == GENERATION
            and KitResolvedStream not in archive.streams, "unsupported SOLIDWORKS archive generation")
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data,
                         Display=ParseDisplay(archive.get(KInformationStream)))
    Require(model.active_configuration_id == 0, "Merge Result requires the active Config-0")
    operations = [op for op in model.operations if op.object_id == owner_id]
    features = [item for item in model.features if item.object_id == owner_id]
    Require(len(operations) == len(features) == 1, "missing or ambiguous extrusion owner")
    operation, = operations
    feature, = features
    Require(feature.class_name in BOSS_CLASSES and operation.kind == "join"
            and operation.family_code == 320 and operation.operation_code == 0
            and operation.schema_code in (64, 192) and operation.profile_id in operation.dependencies
            and feature.native_stream == operation.native_stream == STREAM
            and 0 < feature.native_offset < feature.native_end <= len(data),
            "outside local boss Merge Result scope")
    try:
        field = MergeField(data, operation, feature, FindSpec(archive, data, feature))
    except BodyUnsupported as exc:
        try:
            field = OffsetStartField(archive, data, feature)
        except (ArchiveError, ValueError):
            raise exc from None
    return dict(owner_id=owner_id, owner_name=feature.name, merge=field)


def Project(path, source_sha256, owner_id):
    """Return the authored flag with its source span and an explicit provisional status."""
    result = dict(status="held", source=source_sha256, owner_id=owner_id,
                  registry_admission=False, native_acceptance="not_established")
    try:
        path = Path(path).absolute()
        raw = ReadBytes(path)
        Require(type(owner_id) is int and owner_id > 0 and sha256(raw).hexdigest() == source_sha256,
                "working boss owner or source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(path) == raw, "working boss source changed")
        return dict(result, status="provisional_merge", fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError) as exc:
        return dict(result, reason=str(exc)[:240])
