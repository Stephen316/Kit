# SPDX-License-Identifier: MIT
"""Read the typed simple-hole graph root independently of its position in the part."""

from dataclasses import replace
from hashlib import sha256
from pathlib import Path
from struct import error as StructError, unpack_from

from OperationFields import ReadBytes, Require
from SketchHoleEndSpec import END_CLASS, HOLE_CLASS, MODES


def Layout(context):
    from HoleTypedSupport import _Rules
    from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

    context = _Rules(context)
    layouts = dict(context.LayoutsValue)
    schemas = dict(context.SchemasValue)
    body_slot = NativeField(
        "Branch", "", ModeValue="Expression",
        BodyValue=(NativeField("Embed", "f548", "rf.suObArray"),),
        OtherValue=(NativeField("Fail", "alternate moAtomFeature_c Branch"),),
        ExpressionValue=("compare", ("Eq",), ("class_of", ("node",)), ("literal", HOLE_CLASS)),
    )
    atoms = layouts["moAtomFeature_c"]
    matches = [index for index, field in enumerate(atoms) if field.ExpressionValue ==
               ("compare", ("NotEq",), ("lookup", ("scope",), ("literal", "has_f548")), ("literal", 0))]
    Require(len(matches) == 1, "typed sketch-hole body selector rule differs")
    index = matches[0]
    layouts["moAtomFeature_c"] = (*atoms[:index], replace(atoms[index], BodyValue=(body_slot,)), *atoms[index + 1:])
    for name in ("moEndFace3IntSurfIdRep_c", "moFromSktEnt3IntSurfIdRep_c"):
        layouts[name] = (NativeField("Base", "er.FUN_4bba8790"),
                         *(NativeField("Scalar", field, "i32") for field in ("f38", "f3c", "f40")))
        schemas[name] = (1,)
    return replace(context, LayoutsValue=layouts, SchemasValue=schemas)


def ReadFace(reader, node, part):
    from convert.adapters.solidworks.Archive.Maps.AddEntryMut import AddEntryMut
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Container.Archive import KClassRefKind, KDefinitionKind, ReadTag
    from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
    from convert.adapters.solidworks.Container.LocalFrame import ReadLocalPart
    from convert.adapters.solidworks.Resolved.Support.FaceFrame import CloseFaceFrame, ReadFaceFrame
    from convert.adapters.solidworks.Resolved.Support.FaceSupport import ReadSupportFace

    Require(node.ClassValue == RuntimeClass("moFaceRefPlnData_c", 1), "unsupported hole face-data schema")
    maps = reader.MapValue
    classes = {index: item.EntryValue.NameValue for index, item in maps.EntryMap.items()
               if isinstance(item.EntryValue, RuntimeClass)}
    objects = {index: item.EntryValue.ClassValue.NameValue for index, item in maps.EntryMap.items()
               if isinstance(item.EntryValue, ArchiveNode)}
    data = reader.Cursor.BytesValue[:reader.Cursor.GetEnd()]
    cursor = ArchiveCursor(data, reader.Cursor.GetOffset(), maps.CounterValue, classes, objects)
    cursor.PointerEvents = []
    frame = ReadFaceFrame(cursor)
    cursor.TakePointer(("moCompFace_c",), KDefinitionKind, CompactOnly=True)
    _, owner = ReadLocalPart(cursor, 19000)
    Require(owner == maps.ObjectLookup.get(id(part)) and cursor.ReadInts("<B") == (0,),
            "sketch-hole face belongs to another part or alias")
    face = ReadSupportFace(cursor)
    Require(len(face["ordered_edges"]) == 4 and len({edge["occurrence"] for edge in face["ordered_edges"]}) == 4,
            "unsupported hole support perimeter")
    cursor.ReadNull()
    CloseFaceFrame(cursor, frame)
    for offset, counter, kind, name, index in cursor.PointerEvents:
        Require(counter == maps.CounterValue, "sketch-hole support map counter differs")
        if kind == KDefinitionKind:
            schema = ReadTag(data, offset).schema
            Require(schema == 1 and AddEntryMut(maps, RuntimeClass(name, schema)) == counter,
                    "sketch-hole support class allocation differs")
        if kind in (KDefinitionKind, KClassRefKind):
            allocated = ArchiveNode(RuntimeClass(name, 1), {}, offset, None)
            allocated.IndexValue = AddEntryMut(maps, allocated)
            Require(allocated.IndexValue == index, "sketch-hole support object allocation differs")
    Require(cursor.NextIndex == maps.CounterValue, "sketch-hole support map end differs")
    reader.Cursor.OffsetValue = cursor.Offset
    node.FieldsValue.update(support_primary=face["primary"], support_frame=frame)
    return face


def ReadRoot(archive, data, owner_id, *, bind=None):
    from convert.adapters.solidworks.Archive.Bodies.ReadBodyMut import ReadBodyMut
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
    from convert.adapters.solidworks.Container.Archive import KClassRefKind, KDefinitionKind, ReadTag
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from UpToPlaneEnd import OpenTypedPrefix

    reader, count, part = OpenTypedPrefix(archive, data, len(data) - 4)
    context, = reader.BodyReader.args
    context = Layout(context)
    stack = []
    supports = []
    previous = None

    def ReadBody(current, node):
        stack.append(node.ClassValue.NameValue)
        try:
            if tuple(stack) == (HOLE_CLASS, "moProfileFeature_c", "moCompRefPlane_c", "moRefPlane_c", "moFaceRefPlnData_c"):
                supports.append((node, ReadFace(current, node, part)))
            else:
                ReadBodyMut(context, current, node)
        finally:
            stack.pop()

    reader.BodyReader = ReadBody
    for ordinal in range(count):
        start = reader.Cursor.GetOffset()
        supports.clear()
        node = ReadNodeMut(reader)
        if node is None or node.ClassValue != RuntimeClass(HOLE_CLASS, 1) or NativeNodeId(node) != owner_id:
            previous = node
            continue
        stop = reader.Cursor.GetOffset()
        Require(node.StartOffset == start and node.EndOffset == stop and len(supports) == 1,
                "hole is not a unique materialized graph root")
        if ordinal + 1 == count:
            Require(stop == len(data) - 4 and unpack_from("<i", data, stop)[0] == 0,
                    "sketch-hole graph trailer differs")
            next_class = None
        else:
            tag = ReadTag(data[:-4], stop)
            Require(tag.kind in (KClassRefKind, KDefinitionKind) and stop + tag.size < len(data) - 4,
                    "following feature has no typed graph root")
            entry = reader.MapValue.EntryMap.get(tag.index)
            cls = RuntimeClass(tag.class_name, tag.schema) if tag.kind == KDefinitionKind else getattr(entry, "EntryValue", None)
            Require(isinstance(cls, RuntimeClass), "following feature class is unresolved")
            next_class = cls.NameValue
        face, support = supports[0]
        location = dict(ordinal=ordinal, count=count, next_root_class=next_class)
        if bind is not None:
            Require(previous is not None and previous.ClassValue == RuntimeClass("moExtrusion_c", 1),
                    "no preceding extrusion for nested hole")
            child, = node.FieldsValue["f60"]["list"]["items"]
            location["binding"] = bind(previous, support, part, child["o"], face)
        return node, face, location
    raise ValueError("requested sketch hole was not found as a typed graph root")


def ReadOwned(raw, owner_id):
    from convert.adapters.solidworks import SldprtArchive

    return ReadArchive(SldprtArchive.from_bytes(raw), owner_id)


def ReadArchive(archive, owner_id, *, bind=None):
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Container.Archive import ContainerMo
    from convert.adapters.solidworks.Container.Format import KitResolvedStream
    from convert.adapters.solidworks.Core.Native import DecodeNative
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
    from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
    from InferenceGrid.Authoring.Mirror.Decode import Items, Node
    from UpToPlaneEnd import GENERATION, STREAM

    Require(type(owner_id) is int and owner_id > 0, "invalid sketch-hole owner id")
    Require(archive.format_version == 4 and ContainerMo(archive.streams) == GENERATION
            and KitResolvedStream not in archive.streams, "unsupported sketch-hole archive generation")
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data)
    operations = [op for op in model.operations if op.object_id == owner_id]
    features = [f for f in model.features if f.object_id == owner_id and f.class_name == HOLE_CLASS]
    Require(len(operations) == len(features) == 1, "missing simple sketch-hole owner")
    op, feature = operations[0], features[0]
    Require(feature.kind == "Cut" and op.kind == "hole" and op.name == feature.name
            and feature.native_stream == op.native_stream == STREAM
            and (op.family_code, op.operation_code) == (458, 2) and op.schema_code in (64, 192),
            "outside simple sketch-hole scope")
    root, support, location = ReadRoot(archive, data, owner_id, bind=bind)
    children = NativeRows(root.FieldsValue["f60"]["list"]["items"])
    Require(len(children) == 1 and ReadNativeName(root) == feature.name,
            "typed sketch-hole owner or child roster differs")
    profile = RequireNative(children[0].get("o"), "moProfileFeature_c")
    record = RequireNative(root.FieldsValue.get("f818"), END_CLASS)
    Require(NativeNodeId(profile) == op.profile_id and record.ClassValue == RuntimeClass(END_CLASS, 1)
            and root.StartOffset < profile.StartOffset < support.StartOffset < support.EndOffset <= profile.EndOffset
            <= record.StartOffset < record.EndOffset == root.EndOffset - 12
            and (root.FieldsValue.get("f838"), root.FieldsValue.get("f810")) == (0.0, -1),
            "typed sketch, support and end objects escape their hole owner")
    bodies = NativeRows(root.FieldsValue["f548"]["items"])
    Require(root.FieldsValue["has_f548"] == 1 and len(bodies) == 1
            and RequireNative(bodies[0].get("o"), "moCompSolidBody_c").StartOffset > profile.EndOffset,
            "sketch-hole source body selector differs")
    fields = Node(record, END_CLASS)
    mode = fields["f0c"]
    offset = record.StartOffset + 18
    Require(type(mode) is int and mode in MODES and mode == unpack_from("<i", data, offset)[0]
            and tuple(fields[key] for key in ("f08", "f10", "f88", "f8c", "f128")) == (1, 0, 0, 0, 1)
            and fields["has_f28"] == fields["has_f48"] == 1
            and all(fields[key] is None for key in ("f138", "f90", "f20", "fc8", "fd0"))
            and all(fields[key] == 0 for key in ("fa0", "fb8", "fbc", "fc0", "fc4", "fb0", "fb4", "f12c", "f130"))
            and Node(fields["f140"], "moFromEndSpec_c")["t"] == 0
            and all(not Items(fields[key]) for key in ("f28", "f48", "fe0", "f100")),
            "unsupported sketch-hole direction, end mode or reference state")
    provenance = dict(stream=STREAM, owner_class=HOLE_CLASS, owner_schema=1, owner_offset=root.StartOffset,
                      owner_end=root.EndOffset, record_class=END_CLASS, record_schema=1, record_offset=record.StartOffset,
                      record_end=record.EndOffset, field="f0c", offset=offset, length=4, encoding="i32le")
    return dict(owner_id=owner_id, owner_name=feature.name, profile_id=op.profile_id,
                termination=MODES[mode], termination_code=mode, provenance=provenance, graph_root=location), record, data


def Extract(raw, owner_id):
    """Return the graph-bound ending and its conditional depth for a simple hole."""
    from SketchHoleDepthSpec import ReadDepth

    fields, record, data = ReadOwned(raw, owner_id)
    if fields["termination"] == "through_all":
        Require(record.FieldsValue.get("f18") is None, "through-all sketch-hole carries a blind depth object")
        return dict(fields, depth_m=None, depth_mm=None, depth_provenance=None)
    depth, proof = ReadDepth(record, data, fields["provenance"]["stream"])
    return dict(fields, depth_m=depth, depth_mm=depth * 1000, depth_provenance=proof)


def Project(path, source_sha256, owner_id):
    """Return one source-pinned provisional graph observation."""
    result = dict(status="held", source=source_sha256, owner_id=owner_id, publication=False,
                  native_acceptance="not_established")
    try:
        file = Path(path).absolute()
        raw = ReadBytes(file)
        Require(sha256(raw).hexdigest() == source_sha256, "working sketch-hole source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(file) == raw, "working sketch-hole source changed during decode")
        return dict(result, status="provisional", termination=fields["termination"], depth_m=fields["depth_m"], depth_mm=fields["depth_mm"], fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError) as error:
        return dict(result, reason=str(error)[:240])
