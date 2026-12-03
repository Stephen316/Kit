"""Generate one source-free circular extrusion with a negative one-sided distance."""

import argparse
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from math import isclose, pi
from pathlib import Path
from sys import float_info

from DirectOwned import draft_owned
from Generate import bind_snapshot, set_cylinder_mass
from Snapshot import assemble_topology, tag_snapshot
from Verify import verify_owners
from convert import open_document
from convert.adapters.Fusion.Native.Circular.ReadCircle import ReadCircle
from convert.adapters.Fusion.Native.Circular.RotaryMass import RotaryMass
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphChecks import LinkedNodes
from convert.adapters.Fusion.Native.Graph.GraphValues import MappingItems
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.AttribLinks import AttribLinks
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.SketchAttrib import SketchAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.TagAttrib import TagAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.CoedgeNode import CoedgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.ConeNode import ConeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EdgeNode import EdgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.FaceNode import FaceNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.EmitJournal import EmitJournal
from convert.Formats.Fusion.BrepCodec.Journal.ReadJournal import ReadJournal
from convert.Formats.Fusion.BrepCodec.Models.FeatureTag import FeatureTag
from convert.Formats.Fusion.BrepCodec.Models.SketchLink import SketchLink
from convert.Formats.Fusion.DocumentCodec.Auxiliary.Snapshots.EmitSnapPart import EmitSnapPart
from convert.Formats.Fusion.DocumentCodec.BuildBodyPart import BuildBodyPart
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.Materials.BuildMatPart import BuildMatPart
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSnap import DocumentSnap
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSpec import DocumentSpec
from convert.Formats.Fusion.DocumentCodec.PackDocument import PackDocument
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Design.AddParamMut import ExprText
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Model.CircleCurve import CircleCurve
from convert.Formats.Fusion.DocumentCodec.PartFeatures.Model.ExtrudeSpec import ExtrudeSpec
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from convert.Formats.Fusion.DocumentCodec.Records.EmitDesign import EmitDesign
from convert.Formats.Fusion.GeometryCodec.CylinderBody import CylinderBody
from convert.Formats.Fusion.GeometryCodec.Frustum.FrustumBody import FrustumBody


@dataclass(frozen=True)
class Request:
    title: str
    x_mm: float
    y_mm: float
    radius_mm: float
    distance_mm: float
    mode: str

    def __post_init__(self):
        if not isinstance(self.title, str) or not self.title.strip() or not self.title.isprintable():
            raise ValueError("A printable part title is required")
        quantities = self.x_mm, self.y_mm, self.radius_mm, self.distance_mm
        if any(type(value) not in (int, float) or not -float_info.max <= value <= float_info.max for value in quantities):
            raise ValueError("Circle center, radius and distance require finite millimeter values")
        if self.mode != "one_sided_reverse":
            raise ValueError("Expected the negative one-sided reverse mode")
        if self.radius_mm <= 0 or self.distance_mm >= 0:
            raise ValueError("Reverse extrusion requires a positive radius and a negative distance")

    @property
    def along_mm(self):
        return 0.0

    @property
    def against_mm(self):
        return -self.distance_mm

    def design_spec(self):
        geom = (CircleCurve((self.x_mm, self.y_mm), self.radius_mm),)
        feature = ExtrudeSpec(
            geom, -self.distance_mm, Extent="flip", SketchName="Circle sketch",
            FeatureName="Circular reverse extrusion",
        )
        return DocumentSpec(
            self.title, "length", -self.distance_mm, ProfileKind="part", Features=(feature,)
        )

    def cylinder(self):
        return CylinderBody(
            self.radius_mm, -self.distance_mm,
            (self.x_mm, self.y_mm, self.distance_mm),
        )


def live_roles(design, journal, request):
    (curve,) = (
        record for record in design.Records
        if record.IsPrimary and record.ObjectId == design.Roles["f1_curve0"]
    )
    fields = {field.FieldName: field.Value for field in curve.Frame.Metadata}
    curve_tag = fields["crv_primary_id"]
    if fields["crv_secondary_id"] != 0:
        raise ValueError("Generated circle must have one unsplit curve identity")
    entities = journal.Entities
    (side,) = (
        tag for tag in entities
        if isinstance(tag, TagAttrib)
        and isinstance(owner := entities[tag.Links.OwnerRef], FaceNode)
        and isinstance(entities[owner.Surface], ConeNode)
    )
    (group,) = side.Groups
    (operation,) = group.OperationIds
    center = (request.x_mm / 10, request.y_mm / 10)
    if sum(isinstance(entity, PlaneNode) for entity in entities) != 2:
        raise ValueError("Expected two generated cap planes")
    resolved = tuple(
        replace(entity, OriginCm=(*center, entity.OriginCm[2])) if isinstance(entity, PlaneNode)
        else replace(entity, OriginCm=(*center, 0.0)) if isinstance(entity, ConeNode)
        else entity
        for entity in entities
    )
    return replace(journal, Entities=resolved), curve_tag, operation, group.PrimaryId


def reverse_snapshot(state, curve, operation, side):
    tagged, roots = tag_snapshot(state, curve, (operation,), side)
    source = tagged.Entities
    records = list(source)
    zero_edge = None
    caps = []
    for index, attribute in enumerate(source):
        if not isinstance(attribute, TagAttrib):
            continue
        owner = source[attribute.Links.OwnerRef]
        if isinstance(owner, FaceNode) and isinstance(plane := source[owner.Surface], PlaneNode):
            label = "1" if plane.OriginCm[2] == 0 else "2"
            caps.append(label)
            records[index] = replace(attribute, Groups=(FeatureTag(label, (operation,)),))
        if isinstance(owner, EdgeNode) and source[owner.CurveRef].OriginCm[2] == 0:
            if zero_edge is not None:
                raise ValueError("Expected one physical sketch-coincident rim")
            zero_edge = attribute.Links.OwnerRef
            records[index] = replace(attribute, Groups=(FeatureTag(f"-{curve}", (operation,)),))
    if sorted(caps) != ["1", "2"] or zero_edge is None:
        raise ValueError("Reverse snapshot lost its two physical caps or the zero rim")
    coedges = [
        index for index, entity in enumerate(source)
        if isinstance(entity, CoedgeNode) and entity.EdgeRef == zero_edge
    ]
    if len(coedges) != 2:
        raise ValueError("Expected both uses of the reverse sketch-coincident rim")
    for index in coedges:
        coedge = records[index]
        if coedge.Prefix.Attribute != -1:
            raise ValueError("Reverse coincident rim use already owns an attribute")
        records[index] = replace(coedge, Prefix=replace(coedge.Prefix, Attribute=len(records)))
        records.append(SketchAttrib(AttribLinks(-1, -1, index), SketchLink(curve, 0, 0, 1, 1)))
    return replace(tagged, Entities=tuple(records)), roots


def generate(request):
    spec = request.design_spec()
    author = draft_owned(spec)
    set_cylinder_mass(author, request)
    initial = EmitDesign(author)
    (body,) = BuildBodyPart(spec, initial)
    journal = ReadJournal(body.Payload)
    state = assemble_topology(request.cylinder(), journal.Stamp, journal.Header.IntWidth)
    live, curve, operation, side = live_roles(initial, journal, request)
    snapshot, roots = reverse_snapshot(state, curve, operation, side)
    body = replace(body, Payload=EmitJournal(live))
    part = DocumentSnap(bind_snapshot(author, roots), snapshot)
    design = EmitDesign(author)
    return PackDocument(
        design, spec.Title, (body, *BuildMatPart(design), EmitSnapPart(part)),
        AssetProperties=(("documentName", spec.Title),),
    )


def verify(payload, request):
    model = ReadDocument(payload)
    if ReadDocument(EmitParsed(model)) != model:
        raise ValueError("Typed archive round trip lost generated state")
    graph = BuildGraph(model)
    context = SelectExtrusion(graph)
    roots = verify_owners(model, graph, context)
    circle = ReadCircle(graph, context).Geometry
    document = open_document(payload)
    feature = document.feature_timeline[-1]
    definition = feature.definition
    if (
        document.metadata != {"fusion.read_only": True}
        or type(document).from_json(document.to_json()) != document
        or definition.SideMode != "one_sided"
        or definition.StartOffsetId is not None
        or definition.AgainstParameterId is not None
        or definition.SecondTaperId is not None
        or context.Extrude.Fields["isFlipDirection"] is not False
        or len(graph.ByClass("DcDoubleParameter")) != 2
        or len(graph.ByClass("Parameter")) != 2
    ):
        raise ValueError("Reverse archive has an inconsistent neutral or direction envelope")
    table = graph.Resolve(context.Component.Fields["rParameterTable"])
    lookup = graph.Resolve(table.Fields["rParameterSearchByNameHelper"])
    bindings = (context.Along, context.Taper)
    native = tuple(graph.Resolve(binding.Fields["parameter"]) for binding in bindings)
    names = ("d1", "d2")
    if (
        LinkedNodes(graph, table, "children") != native
        or tuple((row.First, graph.Resolve(row.Second)) for row in MappingItems(lookup.Fields["parameterMap"]))
        != tuple(zip(names, native, strict=True))
        or table.Fields["highWaterMark"] != 2 or context.Fragment.Fields["nextParamId"] != 2
    ):
        raise ValueError("Reverse native parameter allocation disagrees")
    values = (request.distance_mm, 0.0)
    expressions = (f"-( {ExprText(-request.distance_mm)} mm )", "0.0 deg")
    roles = ("AlongDistance", "TaperAngle")
    ids = (definition.AlongParameterId, definition.TaperParameterId)
    for index, (binding, parameter, portable) in enumerate(zip(bindings, native, document.parameters, strict=True)):
        if (
            parameter.Fields["isUserDefined"] is not False
            or parameter.Fields["creationIndex"] != index + 1 or binding.Fields["rparamId"] != index + 1
            or graph.Resolve(parameter.Fields["dcParameter"]) != binding
            or graph.Resolve(binding.Fields["rrOwnerFeature"]) != context.Extrude
            or graph.Resolve(binding.Fields["rParentFeature"]) != context.Extrude
            or parameter.Identity != ids[index] or portable.id != ids[index]
            or portable.owner_id != feature.id or portable.name != names[index]
            or portable.attributes["native_name"] != roles[index]
            or portable.expression.source != expressions[index] or portable.expression.parameter_ids
            or not isclose(portable.value.value, values[index], rel_tol=1e-12, abs_tol=1e-12)
        ):
            raise ValueError("Reverse literal owner or value disagrees")
    (body,) = document.bodies
    top = body.topology
    x, y, r = request.x_mm, request.y_mm, request.radius_mm
    low, high = request.distance_mm, 0.0
    h = -low
    expected = pi * r**2 * h, 2 * pi * r * (r + h), x-r, y-r, low, x+r, y+r, high, x, y, r
    bounds = top.bounding_box
    actual = (
        top.volume, top.surface_area, bounds.minimum.x, bounds.minimum.y, bounds.minimum.z,
        bounds.maximum.x, bounds.maximum.y, bounds.maximum.z, circle.center.x, circle.center.y, circle.radius,
    )
    if (
        (top.solid_count, top.face_count, top.edge_count, top.vertex_count) != (1, 3, 2, 2)
        or not any(material.id == body.material_id for material in document.materials)
        or document.configurations[0].name != request.title
        or any(not isclose(a, b, rel_tol=1e-10, abs_tol=1e-10) for a, b in zip(actual, expected, strict=True))
    ):
        raise ValueError("Generated reverse solid differs from requested analytic geometry")
    RotaryMass(context, FrustumBody(r, r, h, (x, y, low)))
    return {
        "mode": definition.SideMode, "true_height_mm": h, "station_mm": (low, high),
        "volume_mm3": expected[0], "area_mm2": expected[1], "root_ordinals": roots,
        "distance_parameter": ids[0], "taper_parameter": ids[1],
        "user_parameter_count": 0, "strict_read_only": True,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("request", type=Path)
    parser.add_argument("unused_destination", type=Path)
    args = parser.parse_args()
    if args.unused_destination.suffix.lower() != ".f3d":
        parser.error("Destination must use an F3D extension")
    try:
        raw = args.request.read_bytes()
        request = Request(**json.loads(raw))
        payload = generate(request)
        report = verify(payload, request)
        with args.unused_destination.open("xb") as destination:
            destination.write(payload)
    except (OSError, OverflowError, TypeError, ValueError) as error:
        parser.exit(1, f"Source-free reverse span generation refused: {error}\n")
    print(json.dumps({
        **report, "request_sha256": sha256(raw).hexdigest(),
        "candidate_sha256": sha256(payload).hexdigest(),
        "vendor_loadable": False, "application_usable": False,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
