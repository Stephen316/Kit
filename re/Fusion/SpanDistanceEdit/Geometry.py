"""Regenerate the typed solid carriers of the bounded circular-span experiment."""

from dataclasses import replace
from math import isclose

from convert.adapters.Fusion.Native.Circular.Snapshots.SnapFaces import (
    BodyFaces,
    FaceCoedges,
)
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.AsmRoot import AsmRoot
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.BodyNode import BodyNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.ConeNode import ConeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EdgeNode import EdgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PointNode import PointNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.VertexNode import VertexNode
from convert.Formats.Fusion.BrepCodec.Journal.Materialize import Materialize
from convert.Formats.Fusion.BrepCodec.Journal.Planar.MakeLiveTable import MakeLiveTable


def replace_station(point, old, new):
    matches = [
        target
        for source, target in zip(old, new, strict=True)
        if isclose(point[2], source, rel_tol=0, abs_tol=1e-10)
    ]
    if len(matches) != 1:
        raise ValueError("Solid carrier has no unique previous station")
    return (*point[:2], matches[0])


def rebuild_carrier(entity, old, new):
    if isinstance(entity, (PlaneNode, EllipseNode)):
        return replace(entity, OriginCm=replace_station(entity.OriginCm, old, new))
    if isinstance(entity, PointNode):
        return replace(entity, PositionCm=replace_station(entity.PositionCm, old, new))
    if isinstance(entity, ConeNode):
        if not isclose(entity.OriginCm[2], 0, abs_tol=1e-10):
            raise ValueError("Cylinder carrier must start at the sketch plane")
    return entity


def rebuild_history(history, end, old, new):
    states = Materialize(history)
    if {state.StateId for state in states if any(not isinstance(history.Entities[index], AsmRoot) for _, index in state.Versions)} != {end}:
        raise ValueError("Only one nonempty journal state is qualified for this probe")
    live = MakeLiveTable(history, end)
    if {index for index in live.Records if index >= 0} != set(range(len(history.Entities))):
        raise ValueError("History has unreachable geometry revisions")
    return replace(
        history,
        Entities=tuple(rebuild_carrier(entity, old, new) for entity in history.Entities),
    )


def rebuild_snapshot(snapshot, old, new):
    groups = [
        BodyFaces(snapshot, entity)
        for entity in snapshot.Entities
        if isinstance(entity, BodyNode)
    ]
    solids = [faces for faces in groups if len(faces) == 3]
    if sorted(map(len, groups)) != [1, 1, 3]:
        raise ValueError("Expected one solid and separate sketch/profile sheets")
    entities = snapshot.Entities
    faces = solids[0]
    involved = set()
    for face in faces:
        involved.add(face.Surface)
        for coedge in FaceCoedges(snapshot, face):
            edge = entities[coedge.EdgeRef]
            if not isinstance(edge, EdgeNode) or edge.StartVertex != edge.EndVertex:
                raise ValueError("Expected a complete circular rim")
            vertex = entities[edge.StartVertex]
            if not isinstance(vertex, VertexNode):
                raise ValueError("Circular rim has an invalid seam vertex")
            involved.update((edge.CurveRef, vertex.PointRef))
    sheet_carriers = set()
    for sheet in (group[0] for group in groups if len(group) == 1):
        sheet_carriers.add(sheet.Surface)
        for coedge in FaceCoedges(snapshot, sheet):
            edge = entities[coedge.EdgeRef]
            sheet_carriers.add(edge.CurveRef)
            sheet_carriers.add(entities[edge.StartVertex].PointRef)
    if involved & sheet_carriers:
        raise ValueError("Solid and sheet share a mutable carrier")
    return replace(
        snapshot,
        Entities=tuple(
            rebuild_carrier(entity, old, new) if index in involved else entity
            for index, entity in enumerate(entities)
        ),
    )
