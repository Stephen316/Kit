"""Version 2 source-free TwoSides generation for proven positive plain-mm literals."""

import argparse
from dataclasses import dataclass, replace
from hashlib import sha256
import json
from math import isfinite, pi
from pathlib import Path
from re import fullmatch

from DirectOwned import Request as GeometryRequest, draft_owned
from Generate import bind_snapshot, span_tags
from Snapshot import assemble_topology, tag_snapshot
from Verify import verify_owners
from convert import open_document
from convert.adapters.Fusion.Native.Circular.Snapshots.SnapFaces import BodyFaces, FaceCoedges
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.TagAttrib import TagAttrib
from convert.Formats.Fusion.BrepCodec.Journal.EmitJournal import EmitJournal
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.BodyNode import BodyNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.ConeNode import ConeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EdgeNode import EdgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PointNode import PointNode
from convert.Formats.Fusion.BrepCodec.Journal.ReadJournal import ReadJournal
from convert.Formats.Fusion.BrepCodec.Models.FeatureTag import FeatureTag
from convert.Formats.Fusion.DocumentCodec.Auxiliary.Snapshots.EmitSnapPart import EmitSnapPart
from convert.Formats.Fusion.DocumentCodec.BuildBodyPart import BuildBodyPart
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.Materials.BuildMatPart import BuildMatPart
from convert.Formats.Fusion.DocumentCodec.Model.DocumentSnap import DocumentSnap
from convert.Formats.Fusion.DocumentCodec.PackDocument import PackDocument
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from convert.Formats.Fusion.DocumentCodec.Records.EmitDesign import EmitDesign


def evaluate_plain_mm(source):
    if not isinstance(source, str) or fullmatch(r"(?:0|[1-9][0-9]*)(?:\.[0-9]+)? mm", source) is None:
        raise ValueError("Expected a positive plain-mm decimal literal")
    cm = float(source[:-3]) * 0.1
    if not isfinite(cm) or cm <= 0 or not isfinite(cm * 10):
        raise ValueError("Plain-mm literal cannot represent a positive finite extent")
    return cm


@dataclass(frozen=True)
class Request:
    title: str
    x_mm: float
    y_mm: float
    radius_mm: float
    along_expression: str
    against_expression: str

    def wire_stations(self):
        return -evaluate_plain_mm(self.against_expression), evaluate_plain_mm(self.along_expression)

    def geometry(self):
        low, high = self.wire_stations()
        return GeometryRequest(self.title, self.x_mm, self.y_mm, self.radius_mm, high * 10, -low * 10)


def solid_carriers(state):
    (faces,) = (
        nested for entity in state.Entities if isinstance(entity, BodyNode)
        for nested in (BodyFaces(state, entity),) if len(nested) == 3
    )
    planes, curves, points = set(), set(), set()
    for face in faces:
        if isinstance(state.Entities[face.Surface], PlaneNode):
            planes.add(face.Surface)
        for use in FaceCoedges(state, face):
            edge = state.Entities[use.EdgeRef]
            if not isinstance(edge, EdgeNode) or edge.StartVertex != edge.EndVertex:
                raise ValueError("Expected a full circular rim and one seam vertex")
            curves.add(edge.CurveRef)
            points.add(state.Entities[edge.StartVertex].PointRef)
    if {len(planes), len(curves), len(points)} != {2}:
        raise ValueError("Generated solid must own two distinct carriers of each cap type")
    return planes, curves, points


def z_position(node):
    if isinstance(node, PointNode):
        return node.PositionCm[2]
    return node.OriginCm[2]


def exact_cap(node, low, high, center=None):
    source_z = z_position(node)
    if source_z == 0:
        raise ValueError("TwoSides solid caps cannot coincide with the sketch plane")
    target_z = low if source_z < 0 else high
    if isinstance(node, PointNode):
        return replace(node, PositionCm=(*node.PositionCm[:2], target_z))
    xy = center if center is not None else node.OriginCm[:2]
    return replace(node, OriginCm=(*xy, target_z))


def exact_history(journal, low, high, center, curve_tag, operations):
    entities = journal.Entities
    records = []
    actual_lower = []
    for node in entities:
        if isinstance(node, PlaneNode):
            node = exact_cap(node, low, high, center)
        elif isinstance(node, (PointNode, EllipseNode)):
            node = exact_cap(node, low, high)
        elif isinstance(node, ConeNode):
            node = replace(node, OriginCm=(*center, 0.0))
        elif isinstance(node, TagAttrib) and isinstance(owner := entities[node.Links.OwnerRef], EdgeNode):
            below = z_position(entities[owner.CurveRef]) < 0
            expected = f"-{curve_tag}" if below else "-1"
            if node.Groups != (FeatureTag(expected, operations[:1]),):
                raise ValueError("Generated circular rim label disagrees with its station")
            actual_lower.append(below)
            if below:
                node = replace(node, Groups=(FeatureTag("-1", operations[:1]),))
        records.append(node)
    if sorted(actual_lower) != [False, True]:
        raise ValueError("Generated journal lacks one labeled rim per independent station")
    return replace(journal, Entities=tuple(records))


def exact_snapshot(snapshot, low, high, center):
    planes, curves, points = solid_carriers(snapshot)
    return replace(snapshot, Entities=tuple(
        exact_cap(node, low, high, center if index in planes else None)
        if index in planes or index in curves or index in points else node
        for index, node in enumerate(snapshot.Entities)
    ))


def write_mass(author, geometry, low, high):
    r = geometry.radius_mm / 10
    x, y = geometry.x_mm / 10, geometry.y_mm / 10
    z = (low + high) / 2
    h = high - low
    volume = pi * r**2 * h
    lateral = (3 * r**2 + h**2) / 12
    fields = author.FindEntity("body").FieldValues["cache"][0]["fields"]
    fields.update(
        volume=volume, area=2 * pi * r * (r + h), cog={"x": x, "y": y, "z": z},
        moi={
            "x": volume * (lateral + y**2 + z**2),
            "y": volume * (lateral + x**2 + z**2),
            "z": volume * (r**2 / 2 + x**2 + y**2),
        },
        moiOffDiag={"x": -volume * x * y, "y": -volume * x * z, "z": -volume * y * z},
    )


def generate(request):
    low, high = request.wire_stations()
    geometry = request.geometry()
    spec = geometry.design_spec()
    author = draft_owned(spec)
    for role, value, text in (
        ("f1_along", high, request.along_expression),
        ("f1_against", -low, request.against_expression),
    ):
        author.Change(role, value=value)
        author.Change(role + "_parameter", value=value, expression=text)
    write_mass(author, geometry, low, high)
    initial = EmitDesign(author)
    (body,) = BuildBodyPart(spec, initial)
    journal = ReadJournal(body.Payload)
    state = assemble_topology(geometry.cylinder(), journal.Stamp, journal.Header.IntWidth)
    curve_tag, operations, side = span_tags(initial, journal)
    snapshot, roots = tag_snapshot(state, curve_tag, operations, side)
    center = (geometry.x_mm / 10, geometry.y_mm / 10)
    live = exact_history(journal, low, high, center, curve_tag, operations)
    body = replace(body, Payload=EmitJournal(live))
    part = DocumentSnap(bind_snapshot(author, roots), exact_snapshot(snapshot, low, high, center))
    design = EmitDesign(author)
    return PackDocument(
        design, spec.Title, (body, *BuildMatPart(design), EmitSnapPart(part)),
        AssetProperties=(("documentName", spec.Title),),
    )


def verify(payload, request):
    model = ReadDocument(payload)
    if ReadDocument(EmitParsed(model)) != model:
        raise ValueError("Re-emitted archive changed the typed native state")
    document = open_document(payload)
    if document.metadata != {"fusion.read_only": True} or type(document).from_json(document.to_json()) != document:
        raise ValueError("Strict read-only or exact neutral JSON readback disagrees")
    graph = BuildGraph(model)
    context = SelectExtrusion(graph)
    roots = verify_owners(model, graph, context)
    feature = document.feature_timeline[-1]
    definition = feature.definition
    low, high = request.wire_stations()
    expected = (
        (context.Along, "d1", definition.AlongParameterId, high, request.along_expression),
        (graph.Resolve(context.Extrude.Fields["rAgainstDistance"]), "d3",
         definition.AgainstParameterId, -low, request.against_expression),
    )
    if (
        definition.SideMode != "two_sided" or definition.StartOffsetId is not None
        or len(document.parameters) != 4 or len(graph.ByClass("Parameter")) != 4
        or any(p.owner_id != feature.id for p in document.parameters)
    ):
        raise ValueError("Generated span lost its four owned drivers")
    portable = {parameter.id: parameter for parameter in document.parameters}
    for binding, name, identity, raw, expression in expected:
        parameter = graph.Resolve(binding.Fields["parameter"])
        entry = portable[identity]
        if (
            parameter.Identity != identity or graph.Resolve(parameter.Fields["dcParameter"]) != binding
            or parameter.Fields["value"].hex() != raw.hex() or binding.Fields["value"].hex() != raw.hex()
            or entry.name != name or entry.value.value.hex() != (raw * 10).hex()
            or entry.expression.source != expression or entry.expression.parameter_ids
        ):
            raise ValueError("A literal, reciprocal wire value or neutral projection changed")
    journal = model.Bodies[0].History
    snapshot = model.Snapshots[0].Snapshot
    for carrier in (PlaneNode, EllipseNode, PointNode):
        if sorted(z_position(node).hex() for node in journal.Entities if isinstance(node, carrier)) != sorted((low.hex(), high.hex())):
            raise ValueError("Live journal changed an exact native cap station")
    for group in solid_carriers(snapshot):
        if sorted(z_position(snapshot.Entities[index]).hex() for index in group) != sorted((low.hex(), high.hex())):
            raise ValueError("Saved solid changed an exact native cap station")
    (body,) = document.bodies
    bounds = body.topology.bounding_box
    expected_stations = ((low * 10).hex(), (high * 10).hex())
    if (bounds.minimum.z.hex(), bounds.maximum.z.hex()) != expected_stations:
        raise ValueError("Projected cap stations changed the native millimeter doubles")
    return {
        "mode": definition.SideMode,
        "expressions": [request.along_expression, request.against_expression],
        "wire_stations_cm_hex": [low.hex(), high.hex()],
        "neutral_stations_mm_hex": list(expected_stations),
        "snapshot_roots": roots,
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
        parser.exit(1, f"Source-free plain-mm V2 generation refused: {error}\n")
    print(json.dumps({
        **report, "request_sha256": sha256(raw).hexdigest(),
        "candidate_sha256": sha256(payload).hexdigest(),
        "vendor_loadable": False, "application_usable": False,
    }, sort_keys=True))


if __name__ == "__main__":
    main()
