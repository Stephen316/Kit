# SPDX-License-Identifier: MIT
"""Read the opening center and bore axis from an ordinary sketch hole's saved placement."""

from hashlib import sha256
from math import dist, isclose, isfinite
from pathlib import Path
from struct import error as StructError, unpack_from

from OperationFields import ReadBytes, Require
from SketchHoleDiameterSpec import ReadDiameter, STREAM


IDENTITY = (1.0, 0.0, 0.0, 0.0, 1.0, 0.0, 0.0, 0.0, 1.0)


def ReadLocalCenter(sketch, reader, info):
    from convert.adapters.solidworks.Archive.Views.RequireScalar import RequireScalar
    from convert.adapters.solidworks.Core.TypedResolved.Lines.LineIndex import LineIndex
    from convert.adapters.solidworks.Core.TypedResolved.NativeRecord import NativeRecord
    from convert.adapters.solidworks.Core.TypedResolved.NativeRows import NativeRows

    diameter = ReadDiameter(sketch, reader, info)
    arc = NativeRecord(NativeRows(sketch.FieldsValue["arcs"])[0].get("arc"))
    points = NativeRows(sketch.FieldsValue["points"])
    slot = LineIndex(arc, "fdc_s", "fdc", 65535)
    point = NativeRecord(points[slot].get("point"))
    position = NativeRecord(point.get("pos"))
    Require(points[slot].get("kind") == 0 and point.get("ext") is None,
            "sketch-hole circle center is an external point")
    center = [RequireScalar(position.get(axis)) for axis in ("x", "y")]
    return dict(diameter, center_local_m=center, center_point_slot=slot)


def ReadPlacement(data, support, sketch_end, end_start):
    from convert.adapters.solidworks.Container.Archive import KClassRefKind, KDefinitionKind, ReadTag
    from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor, FieldCursor
    from convert.adapters.solidworks.Resolved.Support.FaceFrame import ReadFaceFrame, ReadFacePose

    wrapper, profile = support["spans"]["wrapper"]
    component = support["spans"]["component"][0]
    Require(0 < sketch_end < wrapper < component < profile < end_start < len(data),
            "sketch-hole placement lies outside its typed records")
    tag = ReadTag(data, wrapper)
    Require(not tag.wide and (tag.kind == KClassRefKind or (tag.kind, tag.schema, tag.class_name)
            == (KDefinitionKind, 1, "moFaceRefPlnData_c")), "unsupported typed support frame tag")
    beginning = wrapper + tag.size
    face_cursor = ArchiveCursor(data[:component], beginning, 0, {}, {})
    face = ReadFaceFrame(face_cursor)
    root, normal = face["root_metres"], face["normal_world"]
    Require(face_cursor.Offset == component and list(root) == support["frame"]["root_m"]
            and list(normal) == support["frame"]["normal"], "saved support frame differs from its owned face")
    face_pose_start = beginning + 6 * 8
    face_pose_cursor = FieldCursor(data[:component], face_pose_start)
    face_pose = ReadFacePose(face_pose_cursor)
    profile_cursor = FieldCursor(data[:end_start], profile)
    pose = ReadFacePose(profile_cursor)
    profile_end = profile_cursor.Offset
    Require(pose == face_pose == face["transform"] and profile_cursor.ReadInts("<2H") == (0, 4),
            "sketch-hole profile pose differs from its support or has an auxiliary transform")
    return face, dict(stream=STREAM, support_class="moFaceRefPlnData_c", support_body_offset=beginning,
                      support_pose=dict(offset=face_pose_start, end=face_pose_cursor.Offset),
                      profile_pose=dict(offset=profile, end=profile_end), storage="model_to_sketch")


def InvertPlacement(frame, center_local_m):
    pose = frame["transform"]
    basis = pose["basis"] if pose["basis"] is not None else IDENTITY
    *shift, scale = pose["translation_scale"]
    Require(len(basis) == 9 and len(shift) == 3 and scale == 1.0
            and all(isfinite(value) for value in (*basis, *shift, *center_local_m)),
            "sketch-hole placement must use a finite unit-scale rigid transform")
    axes = tuple(basis[i::3] for i in range(3))
    for i, first in enumerate(axes):
        for j, second in enumerate(axes):
            dot = sum(a * b for a, b in zip(first, second, strict=True))
            Require(isclose(dot, float(i == j), rel_tol=0.0, abs_tol=1e-10), "sketch-hole basis is not orthonormal")
    x, y, z = axes
    cross = (x[1] * y[2] - x[2] * y[1], x[2] * y[0] - x[0] * y[2], x[0] * y[1] - x[1] * y[0])
    Require(dist(cross, z) <= 1e-10 and dist(z, frame["normal_world"]) <= 1e-10,
            "sketch-hole basis disagrees with its oriented support normal")
    origin = [-sum(shift[i] * axes[i][j] for i in range(3)) for j in range(3)]
    Require(dist(origin, frame["root_metres"]) <= 1e-10, "sketch-hole transform origin differs from its support root")
    center = [(origin[i] + center_local_m[0] * x[i] + center_local_m[1] * y[i]) * 1000 for i in range(3)]
    Require(all(isfinite(value) for value in center), "sketch-hole world center is nonfinite")
    return dict(center_world_mm=center, axis_world=[-value if value != 0 else 0.0 for value in z],
                normal_world=list(z), origin_world_mm=[value * 1000 for value in origin],
                x_axis_world=list(x), y_axis_world=list(y))


def Extract(raw, owner_id):
    """Return the source-only hole placement for one exact native owner."""
    from HoleTypedSupport import Extract as ReadSupport, ReadSketch
    from SketchHoleGraphOwner import ReadOwned

    end, record, data = ReadOwned(raw, owner_id)
    direction_offset = record.StartOffset + 12
    Require(record.FieldsValue["f8c"] == unpack_from("<i", data, direction_offset)[0] == 0,
            "sketch-hole saved forward direction differs")
    circle = ReadSketch(raw, ReadLocalCenter)
    support = ReadSupport(raw)
    Require(circle["owner_id"] == end["owner_id"] == owner_id and circle["profile_id"] == end["profile_id"]
            and circle["owner"] == support["hole"] and circle["profile"] == support["sketch"]
            and end["owner_name"] == support["hole_name"], "sketch-hole placement owner differs")
    sketch_span = circle["provenance"]["owners"][0]
    frame, proof = ReadPlacement(data, support, sketch_span["end"], end["provenance"]["record_offset"])
    fields = InvertPlacement(frame, circle["center_local_m"])
    return dict(fields, owner_id=owner_id, profile_id=circle["profile_id"], owner=circle["owner"],
                profile=circle["profile"], center_local_mm=[1000 * p for p in circle["center_local_m"]],
                provenance=dict(placement=proof, support_reference=support["native_reference"],
                                circle=dict(sketch=sketch_span, member_id=circle["provenance"]["circle_id"],
                                            center_slot=circle["center_point_slot"]),
                                forward_end=dict(end["provenance"], field="f8c", offset=direction_offset)))


def Project(path, source_sha256, owner_id):
    """Return one source-pinned provisional center and inward bore axis."""
    result = dict(status="held", source=source_sha256, owner_id=owner_id, publication=False,
                  native_acceptance="not_established")
    try:
        file = Path(path).absolute()
        raw = ReadBytes(file)
        Require(sha256(raw).hexdigest() == source_sha256, "working sketch-hole placement source pin changed")
        fields = Extract(raw, owner_id)
        Require(ReadBytes(file) == raw, "working sketch-hole source changed during decode")
        return dict(result, status="provisional", center_world_mm=fields["center_world_mm"],
                    axis_world=fields["axis_world"], fields=fields)
    except (ValueError, KeyError, TypeError, OSError, StructError) as error:
        return dict(result, reason=str(error)[:240])
