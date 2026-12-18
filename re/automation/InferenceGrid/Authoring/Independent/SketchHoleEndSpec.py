# SPDX-License-Identifier: MIT
"""Read the final schema-1 sketch-hole end object from native source bytes."""

from hashlib import sha256
from pathlib import Path
from struct import error as StructError, pack, unpack_from

from OperationFields import ReadBytes, Require

HOLE_CLASS = "moSketchHole"
END_CLASS = "moEndSpec_c"
MODES = {0: "blind", 1: "through_all"}
END_TRAILER = 16


def ReadEnd(prefix, data, lower):
    from convert.adapters.solidworks.Archive.Maps.ArchiveMaps import ArchiveMaps
    from convert.adapters.solidworks.Archive.Maps.MapSnapshot import MapSnapshot
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Archive.Reading.BinaryReader import BinaryReader
    from convert.adapters.solidworks.Archive.Reading.GraphReader import GraphReader
    from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut

    entries = prefix.MapValue.Snapshot().EntriesValue
    classes = [item.IndexValue for item in entries if item.EntryValue == RuntimeClass(END_CLASS, 1)]
    Require(len(classes) == 1 and 0 < classes[0] < 0x7fff, "unsupported sketch-hole end class tag")
    tag = pack("<H", classes[0] | 0x8000)
    limit = len(data) - END_TRAILER
    Require(lower < limit and data.count(tag, lower, limit) == 1,
            "missing or ambiguous terminal sketch-hole end object")
    position = data.index(tag, lower, limit)
    isolated_base = prefix.MapValue.BaseValue + len(data) + 1
    snapshot = MapSnapshot(isolated_base, entries)
    reader = GraphReader(BinaryReader(data, position, limit), ArchiveMaps(isolated_base, snapshot), prefix.BodyReader)
    node = ReadNodeMut(reader)
    Require(node is not None and node.ClassValue == RuntimeClass(END_CLASS, 1)
            and node.StartOffset == position and node.EndOffset == limit
            and unpack_from("<dii", data, limit) == (0.0, -1, 0),
            "sketch-hole end object does not meet its feature and stream boundaries")
    return node


def ReadOwned(raw, owner_id):
    """Return the bounded end observation and its source graph record."""
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Container.Format import KitResolvedStream
    from convert.adapters.solidworks.Core.Native import DecodeNative
    from InferenceGrid.Authoring.Mirror.Decode import Items, Node
    from UpToPlaneEnd import GENERATION, STREAM, OpenTypedPrefix

    Require(type(owner_id) is int and owner_id > 0, "invalid sketch-hole owner id")
    archive = SldprtArchive.from_bytes(raw)
    Require(archive.format_version == 4 and ContainerMo(archive.streams) == GENERATION
            and KitResolvedStream not in archive.streams, "unsupported sketch-hole archive generation")
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data)
    holes = [feature for feature in model.features if feature.class_name == HOLE_CLASS]
    operations = [op for op in model.operations if op.object_id == owner_id]
    Require(len(holes) == len(operations) == 1 and holes[0].object_id == owner_id,
            "missing or ambiguous sketch-hole owner")
    feature, operation = holes[0], operations[0]
    Require(feature.kind == "Cut" and operation.kind == "hole" and operation.name == feature.name
            and feature.native_stream == operation.native_stream == STREAM
            and (operation.family_code, operation.operation_code) == (458, 2)
            and operation.schema_code in (64, 192), "outside simple sketch-hole scope")
    profiles = [item for item in model.features if item.object_id == operation.profile_id and item.kind == "Sketch"]
    start = feature.native_offset
    Require(type(start) is int and len(profiles) == 1 and profiles[0].native_offset == feature.native_end
            and type(feature.native_end) is int and 0 < start < feature.native_end < len(data),
            "missing ordered sketch-hole profile")
    roots = [cls for cls in model.classes if cls.name == HOLE_CLASS and cls.offset + 6 + len(HOLE_CLASS) == start]
    Require(len(roots) == 1, "missing sketch-hole class declaration")
    root = roots[0].offset
    Require(data[root:start] == pack("<HHH", 0xffff, 1, len(HOLE_CLASS)) + HOLE_CLASS.encode("ascii"),
            "unsupported sketch-hole class schema")
    prefix, root_count, _ = OpenTypedPrefix(archive, data, root)
    Require(root_count >= 2, "missing final sketch-hole graph root")
    for _ in range(root_count - 1):
        previous = ReadNodeMut(prefix)
        Require(previous is not None and previous.ClassValue != RuntimeClass(HOLE_CLASS, 1),
                "unsupported preceding sketch-hole graph root")
    Require(prefix.Cursor.GetOffset() == root, "sketch-hole is outside the final graph root")
    record = ReadEnd(prefix, data, feature.native_end)
    fields = Node(record, END_CLASS)
    mode = fields["f0c"]
    Require(type(mode) is int and mode in MODES and mode == unpack_from("<i", data, record.StartOffset + 18)[0]
            and tuple(fields[key] for key in ("f08", "f10", "f88", "f8c", "f128")) == (1, 0, 0, 0, 1)
            and fields["has_f28"] == fields["has_f48"] == 1
            and all(fields[key] is None for key in ("f138", "f90", "f20", "fc8", "fd0"))
            and all(fields[key] == 0 for key in ("fa0", "fb8", "fbc", "fc0", "fc4", "fb0", "fb4", "f12c", "f130"))
            and Node(fields["f140"], "moFromEndSpec_c")["t"] == 0
            and all(not Items(fields[key]) for key in ("f28", "f48", "fe0", "f100")),
            "unsupported sketch-hole direction, end mode, or reference state")
    if mode == 0:
        depth = fields["f18"]
        Require(depth is not None and depth.ClassValue == RuntimeClass("moDisplayDistanceDim_c", 1)
                and record.StartOffset < depth.StartOffset < depth.EndOffset <= record.EndOffset,
                "blind sketch-hole has no typed end depth object")
    else:
        Require(fields["f18"] is None, "through-all sketch-hole carries a blind depth object")
    return dict(owner_id=owner_id, owner_name=feature.name, profile_id=operation.profile_id,
                termination=MODES[mode], termination_code=mode,
                provenance=dict(stream=STREAM, owner_class=HOLE_CLASS, owner_schema=1, owner_offset=root,
                                record_class=END_CLASS, record_schema=1, record_offset=record.StartOffset,
                                record_end=record.EndOffset, field="f0c", offset=record.StartOffset + 18,
                                length=4, encoding="i32le")), record, data


def Extract(raw, owner_id):
    """Return the serialized first end mode, with no keyword dimension dependency."""
    fields, _, _ = ReadOwned(raw, owner_id)
    return fields


def Project(path, source_sha256, owner_id):
    """Read one pinned source without admitting a rule or claiming native acceptance."""
    result = dict(status="held", source=source_sha256, owner_id=owner_id, publication=False,
                  native_acceptance="not_established")
    try:
        file = Path(path).absolute()
        raw = ReadBytes(file)
        Require(sha256(raw).hexdigest() == source_sha256, "working sketch-hole source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(file) == raw, "working sketch-hole source changed during decode")
        return dict(result, status="provisional", termination=fields["termination"], fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError) as error:
        return dict(result, reason=str(error)[:240])
