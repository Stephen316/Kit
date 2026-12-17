# SPDX-License-Identifier: MIT
"""Read the authored BothDirections switch for one typed SOLIDWORKS boss."""
from hashlib import sha256
from pathlib import Path
from struct import Struct, error as StructError

from BossMergeResult import BOSS_CLASSES, FindSpec, OffsetStartField
from convert.adapters.solidworks import SldprtArchive
from convert.adapters.solidworks.Archive.Bodies.BodyUnsupported import BodyUnsupported
from convert.adapters.solidworks.Container.Archive import ArchiveError, ContainerMo, ReadTag
from convert.adapters.solidworks.Container.Format import KitResolvedStream
from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
from convert.adapters.solidworks.Core.Native import DecodeNative
from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
from InferenceGrid.Authoring.Mirror.Decode import Node
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from UpToPlaneEnd import GENERATION, STREAM


END_HEAD = Struct("<HiiiHii")


def LocalDimension(display):
    fields = Node(display, "moDisplayDistanceDim_c")
    row, = NativeRows(fields["f850"])
    handle = Node(row["o"], "moFeatureDimHandle_c")
    Require(handle["fe8"] is None and handle["f100"] is None,
            "extrusion depth is outside its local handle")
    dimension = handle["ff0"]
    fields = Node(dimension, "ParallelPlaneDistanceDim_c")
    parameter = fields["f28"]
    Node(parameter, "moLengthParameter_c")
    persistent = fields["f50"]
    Require(type(persistent) is int and persistent >= 0, "depth lacks a persistent dimension identity")
    return dimension, parameter, persistent


def ReadDirections(data, operation, feature, start, end, node=None):
    tag = ReadTag(data, start)
    header = start + tag.size
    Require(feature.native_offset < start < header < header + END_HEAD.size <= end <= feature.native_end,
            "extrusion direction belongs outside its feature")
    direction_ref, single, flip, reversed_flag, piece_ref, first_end, second_end = END_HEAD.unpack_from(data, header)
    Require(direction_ref == piece_ref == flip == 0 and single in (0, 1) and reversed_flag in (0, 1)
            and first_end in (0, 4, 6) and second_end == 0
            and (single == 1 or first_end == 0)
            and operation.termination_code in (None, first_end)
            and operation.direction_code in (None, reversed_flag),
            "unsupported or conflicting extrusion direction words")
    if node is None:
        Require((single, first_end, second_end) == (1, 0, 0), "outside the scoped offset start direction")
    else:
        fields = Node(node, "moEndSpec_c")
        Require(tuple(fields[k] for k in ("f138", "f08", "f88", "f8c", "f90", "f0c", "f10"))
                == (None, single, flip, reversed_flag, None, first_end, second_end),
                "raw direction words differ from their typed owner")
        primary, secondary = fields["f18"], fields["f20"]
        Require((primary is None) == (first_end == 4) and (secondary is None) == (single == 1),
                "end mode conflicts with the active depth displays")
        if secondary is not None:
            first = LocalDimension(primary)
            second = LocalDimension(secondary)
            Require(primary is not secondary and first[0] is not second[0]
                    and first[1] is not second[1] and first[2] != second[2],
                    "two-ended extrusion aliases its depth owners")
    return dict(both_directions=single == 0, symmetric=first_end == 6,
                reverse_direction=bool(reversed_flag), first_end_condition=first_end,
                second_end_condition=second_end if single == 0 else None,
                provenance=dict(stream=STREAM, record_class="moEndSpec_c", record_offset=start,
                                record_end=end, field="f08", offset=header + 2, length=4, encoding="i32le"))


def Extract(raw, owner_id):
    archive = SldprtArchive.from_bytes(raw)
    Require(archive.format_version == 4 and ContainerMo(archive.streams) == GENERATION
            and KitResolvedStream not in archive.streams, "unsupported SOLIDWORKS archive generation")
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data,
                         Display=ParseDisplay(archive.get(KInformationStream)))
    Require(model.active_configuration_id == 0, "direction state requires active Config-0")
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
            "outside local boss direction scope")
    try:
        node = FindSpec(archive, data, feature)
    except BodyUnsupported as exc:
        try:
            owner = OffsetStartField(archive, data, feature)
        except (ArchiveError, ValueError):
            raise exc from None
        fields = ReadDirections(data, operation, feature, owner["record_offset"], owner["record_end"])
    else:
        fields = ReadDirections(data, operation, feature, node.StartOffset, node.EndOffset, node)
    return dict(owner_id=owner_id, owner_name=feature.name, **fields)


def Project(path, source_sha256, owner_id):
    """Return the bounded authored state for the requested native boss owner."""
    result = dict(status="held", source=source_sha256, owner_id=owner_id,
                  registry_admission=False, native_acceptance="not_established")
    try:
        path = Path(path).absolute()
        raw = ReadBytes(path)
        Require(type(owner_id) is int and owner_id > 0 and sha256(raw).hexdigest() == source_sha256,
                "working boss owner or source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(path) == raw, "working boss source changed")
        return dict(result, status="provisional_direction_state", fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError) as exc:
        return dict(result, reason=str(exc)[:240])
