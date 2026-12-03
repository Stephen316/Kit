"""Generate a source-free circular extrusion with a literal symmetric extent."""

import argparse
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from math import isclose, pi
from pathlib import Path
from sys import float_info

from DirectOwned import draft_owned
from Generate import align_live_surface_roles, bind_snapshot, set_cylinder_mass, span_tags
from Snapshot import assemble_topology, tag_snapshot
from Verify import verify_owners
from convert import open_document
from convert.adapters.Fusion.Native.Circular.ReadCircle import ReadCircle
from convert.adapters.Fusion.Native.Circular.RotaryMass import RotaryMass
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphChecks import LinkedNodes
from convert.adapters.Fusion.Native.Graph.GraphValues import MappingItems
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.BrepCodec.Journal.EmitJournal import EmitJournal
from convert.Formats.Fusion.BrepCodec.Journal.ReadJournal import ReadJournal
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
        if self.mode not in ("symmetric_full", "symmetric_half"):
            raise ValueError("Expected a supported symmetric measurement mode")
        if min(self.radius_mm, self.along_mm) <= 0 or self.along_mm > float_info.max / 2:
            raise ValueError("Radius and symmetric extent require positive representable dimensions")

    @property
    def along_mm(self):
        return self.distance_mm / 2 if self.mode == "symmetric_full" else self.distance_mm

    @property
    def against_mm(self):
        return self.along_mm

    def design_spec(self):
        geom = (CircleCurve((self.x_mm, self.y_mm), self.radius_mm),)
        total = 2 * self.along_mm
        feature = ExtrudeSpec(
            geom, total, Extent="symmetric", SketchName="Circle sketch",
            FeatureName="Circular symmetric extrusion",
        )
        return DocumentSpec(
            self.title, "length", total, ProfileKind="part", Features=(feature,)
        )

    def cylinder(self):
        return CylinderBody(
            self.radius_mm, 2 * self.along_mm,
            (self.x_mm, self.y_mm, -self.along_mm),
        )


def generate(request):
    spec = request.design_spec()
    author = draft_owned(spec)
    if request.mode == "symmetric_half":
        cm = request.distance_mm / 10
        author.Change("f1_feature", symmetricMeasurementType=2)
        author.Change("f1_along", value=cm)
        author.Change("f1_along_parameter", value=cm, expression=ExprText(request.distance_mm) + " mm")
    set_cylinder_mass(author, request)
    initial = EmitDesign(author)
    (body,) = BuildBodyPart(spec, initial)
    journal = ReadJournal(body.Payload)
    state = assemble_topology(request.cylinder(), journal.Stamp, journal.Header.IntWidth)
    curve_tag, operations, side = span_tags(initial, journal)
    snapshot, roots = tag_snapshot(state, curve_tag, operations, side)
    live = align_live_surface_roles(journal, request, curve_tag, operations)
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
    if document.metadata != {"fusion.read_only": True} or type(document).from_json(document.to_json()) != document:
        raise ValueError("Strict read-only or exact neutral JSON readback disagrees")
    feature = document.feature_timeline[-1]
    definition = feature.definition
    if (
        definition.SideMode != request.mode
        or definition.StartOffsetId is not None
        or definition.AgainstParameterId is not None
        or definition.TaperParameterId != definition.SecondTaperId
        or len(document.parameters) != 2
        or len(graph.ByClass("Parameter")) != 2
        or len(graph.ByClass("DcDoubleParameter")) != 2
        or context.Taper != graph.Resolve(context.Extrude.Fields["side2TaperAngle"])
    ):
        raise ValueError("Symmetric extent does not retain one distance and one shared taper")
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
        raise ValueError("Symmetric native parameter allocation disagrees")
    for binding, parameter, portable, (index, name, role, expression, value, identity) in zip(
        bindings, native, document.parameters,
        (
            (1, "d1", "AlongDistance", ExprText(request.distance_mm) + " mm", request.distance_mm, definition.AlongParameterId),
            (2, "d2", "TaperAngle", "0.0 deg", 0.0, definition.TaperParameterId),
        ),
        strict=True,
    ):
        if (
            parameter.Fields["isUserDefined"] is not False
            or parameter.Fields["creationIndex"] != index or binding.Fields["rparamId"] != index
            or graph.Resolve(parameter.Fields["dcParameter"]) != binding
            or graph.Resolve(binding.Fields["rrOwnerFeature"]) != context.Extrude
            or graph.Resolve(binding.Fields["rParentFeature"]) != context.Extrude
            or parameter.Identity != identity or portable.id != identity
            or portable.owner_id != feature.id or portable.name != name
            or portable.attributes["native_name"] != role
            or portable.expression.source != expression or portable.expression.parameter_ids
            or not isclose(portable.value.value, value, rel_tol=1e-12, abs_tol=1e-12)
        ):
            raise ValueError(f"Symmetric literal owner or value disagrees: {role}")
    (body,) = document.bodies
    top = body.topology
    x, y, r = request.x_mm, request.y_mm, request.radius_mm
    h = request.distance_mm if request.mode == "symmetric_full" else request.distance_mm * 2
    lower, upper = -h / 2, h / 2
    expected = pi * r**2 * h, 2 * pi * r * (r + h), x-r, y-r, lower, x+r, y+r, upper, x, y, r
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
        raise ValueError("Generated symmetric solid differs from requested analytic geometry")
    RotaryMass(context, FrustumBody(r, r, h, (x, y, lower)))
    return {
        "mode": request.mode,
        "true_height_mm": h,
        "station_mm": (lower, upper),
        "volume_mm3": expected[0],
        "area_mm2": expected[1],
        "root_ordinals": roots,
        "distance_parameter": definition.AlongParameterId,
        "shared_taper_parameter": definition.TaperParameterId,
        "user_parameter_count": 0,
        "strict_read_only": True,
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
        parser.exit(1, f"Source-free symmetric span generation refused: {error}\n")
    print(json.dumps({
        **report,
        "request_sha256": sha256(raw).hexdigest(),
        "candidate_sha256": sha256(payload).hexdigest(),
        "vendor_loadable": False,
        "application_usable": False,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
