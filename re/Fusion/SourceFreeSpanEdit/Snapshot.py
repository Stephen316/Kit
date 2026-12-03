"""Form a solved cylinder and two separate planar ownership roots."""

from dataclasses import replace

from convert.adapters.Fusion.Native.Circular.Snapshots.SnapFaces import (
    BodyFaces,
    FaceCoedges,
)
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.AttribLinks import AttribLinks
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.SketchAttrib import SketchAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.TagAttrib import TagAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.BodyNode import BodyNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.ConeNode import ConeNode
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.ReadGeometry import ReadGeometry
from convert.Formats.Fusion.BrepCodec.Models.FeatureTag import FeatureTag
from convert.Formats.Fusion.BrepCodec.Models.SketchLink import SketchLink
from convert.Formats.Fusion.BrepCodec.Topology.OffsetRecord import OffsetRecord
from convert.Formats.Fusion.BrepCodec.Topology.RegionGeometry import BuildCarriers
from convert.Formats.Fusion.BrepCodec.Topology.RegionTopology import BuildRegion
from convert.Formats.Fusion.BrepCodec.Wire.EmitBrepHeader import EmitBrepHeader
from convert.Formats.Fusion.BrepCodec.Wire.EmitBrepRows import EmitBrepRows
from convert.Formats.Fusion.GeometryCodec.CylinderBody import CylinderBody
from convert.Formats.Fusion.GeometryCodec.CylinderRecords import BuildRecords
from convert.Formats.Fusion.GeometryCodec.EncodeSmbName import EncodeSmbName
from convert.Formats.Fusion.GeometryCodec.EntityRef import EntityRef
from convert.Formats.Fusion.GeometryCodec.MakeRecord import MakeRecord


def assemble_topology(solid, stamp, width):
    cylinder = BuildRecords(solid)
    # Insert two roots after the solid root. Both planar carriers start at the sketch plane.
    cylinder_end = len(cylinder) + 2
    circle = CylinderBody(solid.Radius, solid.Height, (*solid.BasePoint[:2], 0.0))
    carriers = BuildCarriers(circle)
    profile = cylinder_end
    sketch = profile + len(BuildRegion(2, profile, True)) + len(carriers)
    records = (
        cylinder[0],
        OffsetRecord(cylinder[1]),
        MakeRecord("body", (EntityRef(profile), EntityRef(-1), EntityRef(-1))),
        MakeRecord("body", (EntityRef(sketch), EntityRef(-1), EntityRef(-1))),
        *(OffsetRecord(row) for row in cylinder[2:]),
        *BuildRegion(2, profile, True),
        *carriers,
        *BuildRegion(3, sketch, False),
        *carriers,
    )
    return ReadGeometry(
        EmitBrepHeader(stamp, 4, False, 10.0, width)
        + EmitBrepRows(records)
        + EncodeSmbName("End-of-ASM-data")
    )


def tag_snapshot(state, curve_tag, operations, side):
    entities = list(state.Entities)

    def attach(owner, attribute):
        entity = entities[owner]
        if entity.Prefix.Attribute != -1:
            raise ValueError("Snapshot attribute has multiple owners")
        links = AttribLinks(-1, -1, owner)
        entities[owner] = replace(entity, Prefix=replace(entity.Prefix, Attribute=len(entities)))
        entities.append(attribute(links))

    rooted = {
        index: BodyFaces(state, entity)
        for index, entity in enumerate(state.Entities)
        if isinstance(entity, BodyNode)
    }
    (solid_root,) = (key for key, faces in rooted.items() if len(faces) == 3)
    sheets = {faces[0].DoubleSided: key for key, faces in rooted.items() if len(faces) == 1}
    if len(rooted) != 3 or set(sheets) != {False, True}:
        raise ValueError("Snapshot requires independently allocated solid, profile and sketch roots")
    faces = rooted[solid_root]
    cap_stations = sorted(
        state.Entities[face.Surface].OriginCm[2]
        for face in faces
        if not isinstance(state.Entities[face.Surface], ConeNode)
    )
    rims = set()
    for face in faces:
        surface = state.Entities[face.Surface]
        if isinstance(surface, ConeNode):
            tags = tuple(FeatureTag(side, (operation,)) for operation in operations)
        else:
            label = "1" if surface.OriginCm[2] == cap_stations[0] else "2"
            tags = (FeatureTag(label, operations[:1]),)
        attach(state.Entities.index(face), lambda links: TagAttrib(links, tags))
        rims.update(use.EdgeRef for use in FaceCoedges(state, face))
    for edge_index in sorted(rims):
        attach(edge_index, lambda links: TagAttrib(links, (FeatureTag("-1", operations[:1]),)))
    for key in (sheets[True], sheets[False]):
        (use,) = FaceCoedges(state, rooted[key][0])
        attach(
            state.Entities.index(use),
            lambda links: SketchAttrib(links, SketchLink(curve_tag, 0, 0, 1, 1)),
        )
        attach(
            use.EdgeRef,
            lambda links: SketchAttrib(links, SketchLink(curve_tag, 0, 1, 1, 1)),
        )
    return replace(state, Entities=tuple(entities)), (solid_root, sheets[True], sheets[False])
