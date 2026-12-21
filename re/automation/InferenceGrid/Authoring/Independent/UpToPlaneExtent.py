# SPDX-License-Identifier: MIT
"""Derive an up-to-plane boss extent from its source-owned start and target."""

from dataclasses import replace
from hashlib import sha256
from math import fsum, isclose, isfinite
from pathlib import Path
from struct import error as StructError

from OperationFields import ReadBytes, Require


def ProfileContext(context):
    from HoleTypedSupport import _Rules
    from convert.adapters.solidworks.Archive.Bodies.NativeField import NativeField

    context = _Rules(context)
    layouts = dict(context.LayoutsValue)
    packet = layouts["mo_loadBodyFromArchive"]
    length = ("lookup", ("scope",), ("literal", "kernel_length"))
    bounds = ("Or", ("compare", ("LtE",), length, ("literal", 0)),
              ("compare", ("Gt",), length, ("literal", 65536)))
    layouts["mo_loadBodyFromArchive"] = (
        packet[0], replace(packet[1], BodyValue=(
            NativeField("Scalar", "kernel_length", "i32"),
            NativeField("Branch", "", ModeValue="Expression", ExpressionValue=bounds,
                        BodyValue=(NativeField("Fail", "out-of-scope profile kernel packet"),)),
            NativeField("Repeat", "packet", CountValue="kernel_length",
                        BodyValue=(NativeField("Scalar", "byte", "u8"),)),
        )),
    )
    saved = layouts["moProfileData.FUN_4bb2ca30"]
    layouts["moProfileData.FUN_4bb2ca30"] = (
        *saved[:-1], replace(saved[-1], BodyValue=(NativeField("Scalar", "secondary_packets", "i32"),)),
    )
    indices = layouts["FUN_4bb09f20"]
    layouts["FUN_4bb09f20"] = (
        indices[0], replace(indices[1], BodyValue=tuple(NativeField("Scalar", name, "u32") for name in
                                                       ("nbytes", "min", "max", "i1", "i2", "i3", "i4"))),
    )

    def AllowProfilePose(rules):
        for rule in rules:
            if any(field.NameValue == "pd_has_fe8" for field in rule.OtherValue):
                placement, pose, switch, auxiliary = rule.OtherValue
                yield replace(rule, OtherValue=(placement, pose, switch, replace(
                    auxiliary, BodyValue=(NativeField("Embed", "pd_fe8", "mgXform_c.restore"),))))
            else:
                yield replace(rule, BodyValue=tuple(AllowProfilePose(rule.BodyValue)),
                              OtherValue=tuple(AllowProfilePose(rule.OtherValue)))

    layouts["moProfileFeature_c"] = tuple(AllowProfilePose(layouts["moProfileFeature_c"]))
    return replace(context, LayoutsValue=layouts)


def ReadEdge(reader, node):
    from convert.adapters.solidworks.Archive.Maps.AddEntryMut import AddEntryMut
    from convert.adapters.solidworks.Archive.Objects.ArchiveNode import ArchiveNode
    from convert.adapters.solidworks.Archive.Objects.RuntimeClass import RuntimeClass
    from convert.adapters.solidworks.Container.Archive import KClassRefKind, KDefinitionKind, ReadTag
    from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
    from convert.adapters.solidworks.Resolved.Cut.CutEdgeRef import ReadCutEdge

    maps = reader.MapValue
    data = reader.Cursor.BytesValue[:reader.Cursor.GetEnd()]
    tag = ReadTag(data, node.StartOffset)
    Require(node.ClassValue == RuntimeClass("moEdgeRef_c", 1) and tag.kind in (KDefinitionKind, KClassRefKind),
            "out-of-scope projected edge")
    start_index = maps.CounterValue - (2 if tag.kind == KDefinitionKind else 1)
    classes = {index: item.EntryValue.NameValue for index, item in maps.EntryMap.items()
               if index < start_index and isinstance(item.EntryValue, RuntimeClass)}
    objects = {index: item.EntryValue.ClassValue.NameValue for index, item in maps.EntryMap.items()
               if index < start_index and isinstance(item.EntryValue, ArchiveNode)}
    cursor = ArchiveCursor(data, node.StartOffset, start_index, classes, objects)
    cursor.PointerEvents = []
    edge = ReadCutEdge(cursor, tag.kind)
    Require(edge["object_index"] == node.IndexValue, "projected edge reuses a different object")
    for offset, counter, kind, name, index in cursor.PointerEvents[1:]:
        Require(counter == maps.CounterValue, "projected edge map counter differs")
        if kind == KDefinitionKind:
            schema = ReadTag(data, offset).schema
            Require(schema == 1 and AddEntryMut(maps, RuntimeClass(name, schema)) == counter,
                    "projected edge class allocation differs")
        if kind in (KDefinitionKind, KClassRefKind):
            slot = ArchiveNode(RuntimeClass(name, 1), {}, offset, None)
            slot.IndexValue = AddEntryMut(maps, slot)
            Require(slot.IndexValue == index, "projected edge object allocation differs")
    Require(cursor.NextIndex == maps.CounterValue, "projected edge map end differs")
    reader.Cursor.OffsetValue = cursor.Offset
    return edge


def CircleSlots(fields):
    from convert.adapters.solidworks.Core.TypedResolved.Lines.LineIndex import LineIndex
    from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
    from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows

    sketch = fields["pd_f80"]
    sketch_fields = sketch.FieldsValue
    row, = NativeRows(sketch_fields.get("arcs"))
    arc = NativeRecord(row.get("arc"))
    seam = LineIndex(arc, "fc8_s", "fc8", 65535)
    center = LineIndex(arc, "fdc_s", "fdc", 65535)
    Require(sketch_fields["narcs"] == 1 and not any(sketch_fields.get(key) for key in
            ("lines", "texts", "hatches", "ellipses", "parabolas", "splines", "planes",
             "cylinders", "spheres", "cones", "parametric", "blocks"))
            and row.get("flags") == 0 and arc.get("ext") is None
            and tuple(arc.get(key) for key in ("f54", "f38", "fd0", "fd8")) == (4, 1, 1, 1)
            and 0 <= seam < sketch_fields["npoints"] and 0 <= center < sketch_fields["npoints"]
            and seam == LineIndex(arc, "fcc_s", "fcc", 65535) and seam != center,
            "up-to-plane scope requires one typed ordinary circle")
    return seam, center


def ReadStart(archive, data, profile, producer, stop, *, bind=None):
    from SketchHoleGraphOwner import ReadFace
    from UpToPlaneEnd import OpenTypedPrefix
    from convert.adapters.solidworks.Archive.Bodies.ReadBodyMut import ReadBodyMut
    from convert.adapters.solidworks.Archive.Reading.ReadGraphNode import ReadNodeMut
    from convert.adapters.solidworks.Container.Archive import ReadTag
    from convert.adapters.solidworks.Core.TypedResolved.NativeNodeId import NativeNodeId
    from convert.adapters.solidworks.Core.TypedResolved.ReadNativeName import ReadNativeName
    from convert.adapters.solidworks.Core.TypedResolved.RequireNative import RequireNative
    from convert.adapters.solidworks.Resolved.FaceIdentity import SurfaceKey

    reader, count, part = OpenTypedPrefix(archive, data, stop)
    context, = reader.BodyReader.args
    extended = ProfileContext(context)
    stack = []
    faces = []
    supports = []
    edges = []
    typed_producer = None

    def ReadBody(current, node):
        stack.append(node.ClassValue.NameValue)
        try:
            path = tuple(stack)
            if path == ("moProfileFeature_c", "moEdgeRef_c"):
                Require(len(edges) < 4, "profile has extra projected edges")
                edges.append(ReadEdge(current, node))
            elif path == ("moProfileFeature_c", "moCompRefPlane_c", "moRefPlane_c", "moFaceRefPlnData_c"):
                supports.append(ReadFace(current, node, part))
                faces.append(node)
            else:
                ReadBodyMut(extended, current, node)
        finally:
            stack.pop()

    for _ in range(count):
        start = reader.Cursor.GetOffset()
        Require(start < stop, "profile is absent before up-to-plane feature")
        if start + ReadTag(data, start).size == profile.native_offset:
            reader.BodyReader = ReadBody
            node = RequireNative(ReadNodeMut(reader), "moProfileFeature_c")
            Require(NativeNodeId(node) == profile.object_id and ReadNativeName(node) == profile.name
                    and node.StartOffset == start < node.EndOffset <= profile.native_end <= stop
                    and typed_producer is not None, "profile does not bind to its actual preceding producer")
            break
        prior = ReadNodeMut(reader)
        if prior is not None and prior.ClassValue.NameValue == "moExtrusion_c" and NativeNodeId(prior) == producer.object_id:
            Require(prior.StartOffset == start and ReadNativeName(prior) == producer.name
                    and start + ReadTag(data, start).size == producer.native_offset
                    and prior.EndOffset <= producer.native_end <= profile.native_offset,
                    "profile cap producer does not bind to its typed feature")
            typed_producer = prior
    else:
        raise ValueError("no exact typed profile root")

    fields = node.FieldsValue
    sketch = RequireNative(fields.get("pd_f80"), "sgSketch")
    seam, center = CircleSlots(fields)
    reference = RequireNative(fields.get("pd_f78"), "moCompRefPlane_c")
    component = RequireNative(reference.FieldsValue["f58"], "moUnitComponent_c")
    plane = RequireNative(reference.FieldsValue["ff8"], "moRefPlane_c")
    face = RequireNative(plane.FieldsValue["f6f8"], "moFaceRefPlnData_c")
    Require(component.FieldsValue["owner"] is part and not component.FieldsValue["has_ext"]
            and reference.FieldsValue["ff0"]["f00"] == -1
            and faces == [face] and node.StartOffset < sketch.StartOffset < sketch.EndOffset
            <= reference.StartOffset < plane.StartOffset
            < face.StartOffset < face.EndOffset <= plane.EndOffset <= reference.EndOffset < node.EndOffset,
            "face profile does not own one local embedded support plane")
    body = fields["ca30"]
    index = body["f188"]
    Require(body["f10"] == 3 and body["f198"]["empty"] == 0 and body["n238"] == 0
            and body["secondary_packets"] == 0 and fields["f3b8"] is None
            and [index[key] for key in ("elem", "nbytes", "min", "max")] == [4, 16, 1, 4]
            and {index[f"i{i}"] for i in range(1, 5)} == {1, 2, 3, 4},
            "out-of-scope saved sketch body framing")
    saved_frame = face.FieldsValue["support_frame"]
    cap = face.FieldsValue["support_primary"]
    Require(cap["feature_id"] == producer.object_id and len(edges) == 4
            and all(SurfaceKey(edge["primary"]) == SurfaceKey(cap) for edge in edges)
            and {edge["boundary_occurrences"][0] for edge in edges} == {1, 2, 3, 4},
            "profile edges and face do not belong to one local cap")
    origin, normal = PlaceProfile(fields, saved_frame)
    result = dict(origin_mm=[value * 1000 for value in origin], normal=list(normal), cap=cap,
                profile_range=[node.StartOffset, node.EndOffset],
                sketch_range=[sketch.StartOffset, sketch.EndOffset],
                component_range=[reference.StartOffset, reference.EndOffset],
                face_range=[face.StartOffset, face.EndOffset], profile_pose_offset=reference.EndOffset)
    if bind is not None:
        result["binding"] = bind(typed_producer, supports[0], fields, seam, center)
    return result


def Dot(first, second):
    return fsum(a * b for a, b in zip(first, second, strict=True))


def ProfilePose(fields):
    from convert.adapters.solidworks.Container.PlaneBasis import IsOrthonormal, KUnitRows, MatrixAxes
    from convert.adapters.solidworks.Archive.Construction.Geometry.CrossVector import CrossVector

    Require(fields["has_matrix"] in (0, 1) and fields["f70"] == 1 and fields["f78"] == 0,
            "profile pose is not a unit-scale rigid transform")
    basis = tuple(fields["f08"][f"m{i}"] for i in range(9)) if fields["has_matrix"] else KUnitRows
    axes = MatrixAxes(basis)
    shift = tuple(fields[key] for key in ("f58", "f60", "f68"))
    Require(IsOrthonormal(axes) and isclose(Dot(CrossVector(axes[0], axes[1]), axes[2]), 1.0, abs_tol=1e-10)
            and all(isfinite(x) for x in shift), "invalid profile axes or translation")
    return axes, shift


def PlaceProfile(fields, face):
    from convert.adapters.solidworks.Container.PlaneBasis import KUnitRows, MatrixAxes
    from convert.adapters.solidworks.Core.Cut.FaceChart import PlaceCutFrame

    PlaceCutFrame(face)
    face_pose = face["transform"]
    face_axes = MatrixAxes(face_pose["basis"] if face_pose["basis"] is not None else KUnitRows)
    face_shift = face_pose["translation_scale"][:3]
    profile_axes, profile_shift = ProfilePose(fields["pd_ff0"])
    Require(fields["pd_has_fe8"] in (0, 1), "unknown auxiliary profile pose branch")
    if fields["pd_has_fe8"]:
        aux_axes, aux_shift = ProfilePose(fields["pd_fe8"])
    else:
        aux_axes, aux_shift = MatrixAxes(KUnitRows), (0.0, 0.0, 0.0)
    close = lambda a, b: isclose(a, b, abs_tol=1e-10, rel_tol=0)
    Require(all(close(Dot(aux, column), actual) for aux, axis in zip(aux_axes, profile_axes, strict=True)
                for column, actual in zip(zip(*face_axes, strict=True), axis, strict=True))
            and all(close(Dot(face_shift, aux) + shift, actual)
                    for aux, shift, actual in zip(aux_axes, aux_shift, profile_shift, strict=True))
            and all(close(a, b) for a, b in zip(profile_axes[2], face["normal_world"], strict=True)),
            "profile and auxiliary placement disagree with the oriented local face")
    origin = tuple(-Dot(profile_shift, column) for column in zip(*profile_axes, strict=True))
    separation = Dot((a - b for a, b in zip(origin, face["root_metres"], strict=True)), profile_axes[2])
    Require(close(separation, 0), "profile placement lies outside the local cap plane")
    return origin, profile_axes[2]


def RayExtent(origin, direction, target, normal):
    alignment = Dot(direction, normal)
    Require(all(isclose(value, 1.0, abs_tol=1e-10, rel_tol=0)
                for value in (Dot(direction, direction), Dot(normal, normal), abs(alignment))),
            "only a parallel up-to-plane target gives a single axial extent")
    extent = Dot((b - a for a, b in zip(origin, target, strict=True)), normal) / alignment
    Require(isfinite(extent) and extent > 0, "target does not lie in the forward profile direction")
    return extent, [x + extent * n for x, n in zip(origin, direction, strict=True)]


def Extract(raw, owner_id):
    from UpToPlaneEnd import Extract as ReadTarget, STREAM
    from convert.adapters.solidworks import SldprtArchive
    from convert.adapters.solidworks.Core.Adapter import KInformationStream, ParseDisplay
    from convert.adapters.solidworks.Core.Native import DecodeNative

    Require(type(owner_id) is int and owner_id > 0, "invalid up-to-plane feature owner")
    target = ReadTarget(raw, owner_id)
    archive = SldprtArchive.from_bytes(raw)
    data = archive.require(STREAM)
    model = DecodeNative(archive.require("swXmlContents/KeyWords"), data,
                         Display=ParseDisplay(archive.get(KInformationStream)))
    operation, = [op for op in model.operations if op.object_id == owner_id]
    profile, = [sk for sk in model.sketches if sk.object_id == operation.profile_id]
    seed_id, = [value for value in operation.dependencies if value != profile.object_id]
    producer, = [f for f in model.features if f.object_id == seed_id and f.class_name == "moExtrusion_c"]
    Require(model.active_configuration_id == 0 and profile.object_id in operation.dependencies
            and profile.native_stream == producer.native_stream == STREAM and target["depth_m"] is None,
            "outside bounded up-to-plane cap and circle profile")
    start = ReadStart(archive, data, profile, producer, target["target_offset"])
    extent, end = RayExtent(start["origin_mm"], start["normal"], [n * 1000 for n in target["point_m"]],
                            target["normal"])
    return dict(target, profile_id=profile.object_id, profile_name=profile.name,
                support_producer_id=producer.object_id, support_producer_name=producer.name,
                start=start, end_world_mm=end, extent_m=extent / 1000, extent_mm=extent,
                axial_interval_mm=[0.0, extent], extent_kind="derived_from_local_planes")


def Project(path, source_sha256, owner_id):
    result = dict(status="held", source=source_sha256, owner_id=owner_id,
                  publication=False, native_acceptance="not_established")
    try:
        file = Path(path).absolute()
        raw = ReadBytes(file)
        Require(sha256(raw).hexdigest() == source_sha256, "working up-to-plane source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(file) == raw, "working up-to-plane source changed during decode")
        return dict(result, status="provisional_extent", fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError, IndexError, OverflowError) as error:
        return dict(result, reason=str(error)[:240])
