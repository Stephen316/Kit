"""Project the witnessed unequal TwoPoints revolve into an explicitly research-only neutral graph."""

import argparse
from dataclasses import replace
from hashlib import sha256
import json
from math import cos, dist, sin
from pathlib import Path
import sys
from types import SimpleNamespace

checkout = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(checkout / "src"), str(checkout / "re/Fusion/Study")]

from convert.adapters.Fusion.Native.Circular.DualSides.ReadDualLive import ReadDualLive
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphChecks import EmptyFields, LinkedNodes, RequireFields, ResolveField
from convert.adapters.Fusion.Native.Graph.GraphValues import CheckIdentity, NumberValue, ObjectFields, PointCoords, SeriesItems
from convert.adapters.Fusion.Native.Graph.OrderedFeatures import OrderedFeatures
from convert.adapters.Fusion.Native.Parameters.ParamExpression import ParamExpression
from convert.adapters.Fusion.Native.Projection.ReadMaterial import ReadMaterial
from convert.adapters.Fusion.Native.Rectangle.CurveTags import CurveTag, SketchTag
from convert.adapters.Fusion.Native.Rectangle.ReadLine import ReadLine
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.CoedgeNode import CoedgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.ConeNode import ConeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EdgeNode import EdgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.FaceNode import FaceNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.LoopNode import LoopNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PointNode import PointNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.StraightNode import StraightNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.VertexNode import VertexNode
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from convert.Formats.Fusion.EntityCodec.Model.ValuePair import ValuePair
from convert.Formats.Fusion.Revolves.AngleRevValues import ReadAngleSpan
from convert.Formats.Fusion.Revolves.BodyMeridian import ReadMeridian
from convert.Formats.Fusion.Revolves.BuildRevGeom import BuildRevGeom
from convert.Geometry.Revolve.SweepVector import CrossVector
from interchange.brep.Curves.BrepCurves import CircleCurve, LineCurve
from interchange.brep.Surfaces.BrepSurfaces import CylinderSurface, PlaneSurface
from interchange.document.Validation.AngleRevValidate import GetAngleRevErrs
from interchange.document.Validation.StepLinkValidate import GetStepErrors
from interchange.Enums.EnumFeatures import BooleanOp, FeatureKind
from interchange.Enums.EnumGeometry import GeometryKind
from interchange.Enums.EnumValues import ValueKind
from interchange.Features.FeatureAngleRev import AngularRevolve
from interchange.Features.FeatureBody import DesignBody
from interchange.Features.FeatureStep import FeatureStep
from interchange.geometry.Models.GeometryCurves import PointGeometry
from interchange.geometry.Models.Selection import Selection, SelectPathElem
from interchange.geometry.Models.Sketch import Sketch, SketchEntity
from interchange.geometry.Models.SupportPlane import SupportPlane
from interchange.geometry.Models.Transform import KTransformIdentity
from interchange.geometry.Models.VectorPlane import PlaneVector
from interchange.geometry.Models.VectorSpace import SpaceVector
from interchange.Records.RecordParameter import Parameter, ParameterValue
from interchange.Records.RecordProvenance import Provenance
from interchange.Records.RecordTopology import TopologyCounts
from interchange.serialization.JsonCodec import DumpJson, LoadJson
from ReadProof import close, only, prove_archive, require
from RunProof import rows_from


def xyz(vector):
    return vector.x, vector.y, vector.z


def origin(node):
    return Provenance("fusion.f3d", str(node.ObjectId))


def project_plane(graph, component, sketch, feature):
    plane = ResolveField(graph, sketch, "UCS", "CoordinateSystem")
    matrix = ResolveField(graph, feature, "rSketchPlaneMatrix", "DRMatrix")
    reference = only(LinkedNodes(graph, matrix, "dataRefs"), "owned XY datum recipe")
    recipe = ResolveField(graph, reference, "rRecipe", "EntityRecipe")
    datum = graph.ResolveId(recipe.Fields["m_entityId"])
    collection = ResolveField(graph, component, "m_rOriginWorkGeometry", "OriginWorkGeometry")
    require(datum.ClassName == "WorkPlane" and datum in LinkedNodes(graph, collection, "children")
            and graph.Resolve(datum.Fields["rParent"]) == collection
            and graph.Resolve(collection.Fields["rParent"]) == component
            and graph.Resolve(plane.Fields["rParent"]) == component,
            "Sketch frame does not reference its component origin plane")
    RequireFields(datum, {"originName": "XY", "isOrigin": True, "rDcNode": None})
    placement = ObjectFields(datum.Fields["plane"])
    require(placement["normalReversed"] is False
            and PointCoords(placement["origin"]) == (0.0, 0.0, 0.0)
            and PointCoords(placement["uAxis"]) == (1.0, 0.0, 0.0)
            and PointCoords(placement["vAxis"]) == (0.0, 1.0, 0.0), "Unsupported native XY datum sense")
    for value in (plane.Fields["transform"], matrix.Fields["matrix3d"], sketch.Fields["occurrenceTransform"]):
        CheckIdentity(value)
    return SupportPlane(plane.Identity, "XY", KTransformIdentity, provenance=origin(plane))


def project_sketch(graph, component, feature, line_count):
    sketch = ResolveField(graph, feature, "rSketch", "MSketch")
    sketches = ResolveField(graph, component, "rSketches", "Sketches")
    require(graph.Resolve(sketch.Fields["rDcNode"]) == feature
            and graph.Resolve(sketch.Fields["rParent"]) == sketches
            and graph.Resolve(sketches.Fields["rParent"]) == component,
            "Neutral sketch has another owner")
    RequireFields(sketch, {"flag": 0, "placementFaceBody": None})
    EmptyFields(sketch, ("constraints", "dimensions", "offsets"))
    EmptyFields(feature, ("dcParameters", "sketchProjects", "sketchIsoCurves", "sketchSurfaces", "meshSections"))
    frame = project_plane(graph, component, sketch, feature)
    nodes = LinkedNodes(graph, sketch, "children")
    entities, lines = [], []
    for node in nodes:
        require(graph.Resolve(node.Fields["rParent"]) == sketch, "Sketch entity has another owner")
        RequireFields(node, {"isProjected": False, "isCachedProjected": False})
        attributes = {}
        if node.ClassName == "Point3D":
            x, y, z = PointCoords(node.Fields["point"])
            require(z == 0.0, "Source point is outside its saved XY plane")
            kind = GeometryKind.KPoint
            geometry = PointGeometry(PlaneVector(x * 10, y * 10))
            attributes["fusion.point_tag"] = only(
                (field.Value for field in node.Frame.Metadata or () if field.FieldName == "pt_tag"),
                "native point tag")
            attributes["fusion.point_special_type"] = node.Fields["specialType"]
        else:
            require(node.ClassName == "Line3D", "Unsupported saved sketch entity")
            kind = GeometryKind.KLine
            geometry = ReadLine(graph, node, (0.0, 0.0, 1.0))
            ends = tuple(ResolveField(graph, node, key, "Point3D") for key in ("rStartPoint", "rEndPoint"))
            require(all(end in nodes and graph.Resolve(end.Fields["rParent"]) == sketch for end in ends),
                    "Line endpoints leave the selected sketch")
            attributes["fusion.endpoint_ids"] = tuple(end.Identity for end in ends)
            attributes["fusion.curve_tag"] = CurveTag(node)
            lines.append(node)
        entities.append(SketchEntity(node.Identity, kind, geometry,
                                     fixed=node.Fields["isFixed"], provenance=origin(node), attributes=attributes))
    require(len(lines) == line_count and len(entities) == (3 if line_count == 0 else 13),
            "Neutral sketch inventory is outside the witnessed source scope")
    return sketch, Sketch(sketch.Identity, sketch.Fields["userName"], frame.id, tuple(entities),
                          provenance=origin(sketch)), frame, tuple(lines)


def project_profile(graph, model, revolve, sketch, native, lines):
    profile = only(LinkedNodes(graph, revolve, "profileDataRefs"), "revolve profile")
    region = only(LinkedNodes(graph, profile, "dataRefs"), "profile region")
    recipe = ResolveField(graph, region, "rRecipe", "SketchRegionRecipe")
    scope = ObjectFields(region.Fields["rScope"])
    require(scope == {"assetId": model.Asset.AssetId, "scopeEntityIdentifier": str(native.ObjectId),
                      "scopeIdType": 1, "segmentId": native.SegmentId}
            and graph.Resolve(recipe.Fields["rSketchRegionRef"]) == region,
            "Profile recipe has another sketch owner")
    fields = ObjectFields(only(SeriesItems(recipe.Fields["skRegionRecipe"]), "profile recipe"))
    boundary = only(SeriesItems(fields["faceRecipe"]), "profile boundary")
    require(isinstance(boundary, ValuePair) and boundary.Second is True
            and not SeriesItems(fields["originalFaceRecipes"]), "Unsupported selected loop material sense")
    tags = tuple(SketchTag(tag, 0) for tag in SeriesItems(boundary.First))
    by_tag = {CurveTag(line): line for line in lines}
    require(len(tags) == len(set(tags)) == len(by_tag) == 4 and set(tags) == set(by_tag),
            "Selected recipe does not consume exactly the native sketch lines")
    by_id = {entity.id: entity for entity in sketch.entities}
    written_order = tuple(line.Identity for line in lines)
    values = tuple(by_id[line].geometry for line in written_order)
    require(all(first.end == second.start for first, second in zip(values, values[1:] + values[:1], strict=True)),
            "Profile sketch children do not form one directed closed line ring")
    sketch = replace(sketch, closed_profile_entity_ids=(written_order,))
    selection = Selection(region.Identity, "Selected revolve profile", (SelectPathElem("sketch", sketch.id),),
                          query={"fusion.native_recipe_entity_ids": tuple(by_tag[tag].Identity for tag in tags)},
                          provenance=origin(recipe))
    return sketch, selection, written_order, values


def project_angles(graph, component, revolve, proof):
    table = ResolveField(graph, component, "rParameterTable", "ParameterTable")
    rows = LinkedNodes(graph, table, "children")
    require(len(rows) == 2, "Unaccounted model parameters in typed projection")
    result = []
    for role, identity, amount in proof["angles"]:
        node = graph.ResolveId(identity)
        RequireFields(node, {"name": role, "unit": "deg", "isUserDefined": False,
                             "isDriven": False, "isDirty": False, "isOrphan": False, "expressionType": 0})
        require(node in rows and NumberValue(node.Fields["value"]) == amount, "Proved angular source changed")
        expression = ParamExpression(node, {})
        require(not expression.parameter_ids, "Revolve requires independently editable literal angles")
        result.append(Parameter(node.Identity, node.Fields["userName"], ParameterValue(amount, ValueKind.KAngle, "rad"),
                                expression=expression, owner_id=revolve.Identity, provenance=origin(node),
                                attributes={"native_name": role, "fusion.binding_id": graph.Resolve(node.Fields["dcParameter"]).ObjectId}))
    return tuple(result)


def project_axis(graph, axis_feature, revolve, support, proof):
    node = graph.ResolveId(proof["axis"]["work_axis"])
    data_ref = ResolveField(graph, revolve, "rAxisDataRef", "ModelDataRef")
    point_ids = tuple(graph.ResolveId(row["point"]).Identity for row in proof["axis"]["ordered_points"])
    require(len(set(point_ids)) == 2 and set(point_ids) <= {entity.id for entity in support.entities},
            "Neutral axis does not link the proved ordered sketch points")
    points = tuple(Selection(graph.ResolveId(row["reference"]).Identity, f"Axis point {index + 1}",
                             (SelectPathElem("sketch", support.id), SelectPathElem("sketch_entity", point)),
                             point=SpaceVector(*(value * 10 for value in row["coordinates_cm"])),
                             provenance=origin(graph.ResolveId(row["recipe"])))
                   for index, (row, point) in enumerate(zip(proof["axis"]["ordered_points"], point_ids, strict=True)))
    anchor = SpaceVector(*(value * 10 for value in proof["axis"]["origin_cm"]))
    direction = SpaceVector(*proof["axis"]["direction"])
    axis = Selection(data_ref.Identity, node.Fields["userName"], (SelectPathElem("feature", axis_feature.Identity),),
                     query={"kind": "construction_axis_two_points", "ordered_point_selection_ids": tuple(s.id for s in points)},
                     point=anchor, provenance=origin(node))
    return points, axis, anchor, direction


def moments(meridian, anchor, axis, radial, start, end, volume):
    radii = sorted({radius for radius, height in meridian})
    heights = sorted({height for radius, height in meridian})
    require(len(radii) == len(heights) == 2 and set(meridian) == {(r, h) for r in radii for h in heights}
            and 0 < radii[0] < radii[1], "Exact source sweep requires a radial rectangle")
    inner, outer = radii
    low, high = heights
    width = end - start
    radial_mean = 2 * (outer**3 - inner**3) / (3 * (outer**2 - inner**2))
    radial_second = (outer**2 + inner**2) / 2
    axial_mean, axial_second = (low + high) / 2, (low**2 + low * high + high**2) / 3
    cosine, sine = (sin(end) - sin(start)) / width, (cos(start) - cos(end)) / width
    cosine_sq = 0.5 + (sin(2 * end) - sin(2 * start)) / (4 * width)
    product = (cos(2 * start) - cos(2 * end)) / (4 * width)
    mean = (radial_mean * cosine, radial_mean * sine, axial_mean)
    seconds = ((radial_second * cosine_sq, radial_second * product, mean[0] * mean[2]),
               (radial_second * product, radial_second * (1 - cosine_sq), mean[1] * mean[2]),
               (mean[0] * mean[2], mean[1] * mean[2], axial_second))
    frame = tuple(zip(xyz(radial), xyz(CrossVector(axis, radial)), xyz(axis), strict=True))
    center = tuple(a + sum(x * y for x, y in zip(v, mean, strict=True))
                   for a, v in zip(xyz(anchor), frame, strict=True))
    offset = xyz(anchor)
    world = tuple(tuple(offset[i] * center[j] + offset[j] * center[i] - offset[i] * offset[j]
                        + sum(frame[i][p] * seconds[p][q] * frame[j][q] for p in range(3) for q in range(3))
                        for j in range(3)) for i in range(3))
    diagonal = tuple(volume * sum(world[j][j] for j in range(3) if j != i) for i in range(3))
    offdiag = tuple(-volume * world[i][j] for i, j in ((0, 1), (0, 2), (1, 2)))
    return center, diagonal, offdiag


def compare_topology(brep, live):
    vertices, edges = {}, {}
    for index, value in enumerate(live.Entities):
        if isinstance(value, VertexNode):
            point = live.Entities[value.PointRef]
            require(isinstance(point, PointNode), "Native vertex lacks typed position")
            vertices[index] = only((v.id for v in brep.vertices if dist(xyz(v.point), tuple(x * 10 for x in point.PositionCm)) < 1e-7),
                                   "matching analytic and native vertex")
    require(len(vertices) == len(set(vertices.values())) == len(brep.vertices), "Vertex map is not bijective")
    curves = {curve.id: curve for curve in brep.curves}
    for index, value in enumerate(live.Entities):
        if isinstance(value, EdgeNode):
            native_curve = live.Entities[value.CurveRef]
            curve_type = CircleCurve if isinstance(native_curve, EllipseNode) else LineCurve
            require(isinstance(native_curve, (EllipseNode, StraightNode)), "Unsupported native edge carrier")
            edge = only((e for e in brep.edges if {e.start_vertex_id, e.end_vertex_id} ==
                         {vertices[value.StartVertex], vertices[value.EndVertex]} and isinstance(curves[e.curve_id], curve_type)),
                        "matching edge endpoint incidence and carrier family")
            edges[index] = edge.id
    require(len(edges) == len(set(edges.values())) == len(brep.edges), "Edge map is not bijective")
    coedges = {item.id: item for item in brep.coedges}
    loops = {item.id: item for item in brep.loops}
    surfaces = {item.id: item for item in brep.surfaces}
    faces = {}
    for index, face in enumerate(live.Entities):
        if not isinstance(face, FaceNode):
            continue
        loop = live.Entities[face.FirstLoop]
        require(isinstance(loop, LoopNode) and loop.NextLoop == -1, "Native revolve face requires one loop")
        visited = set()
        cursor = loop.FirstCoedge
        edge_ids = set()
        while cursor not in visited:
            use = live.Entities[cursor]
            require(isinstance(use, CoedgeNode) and use.OwnerLoop == face.FirstLoop, "Face coedge leaves its native loop")
            visited.add(cursor)
            edge_ids.add(edges[use.EdgeRef])
            cursor = use.NextCoedge
        require(cursor == loop.FirstCoedge and len(visited) == len(edge_ids) == 4, "Native coedge loop is not a closed quarter-boundary ring")
        carrier = live.Entities[face.Surface]
        kind = CylinderSurface if isinstance(carrier, ConeNode) else PlaneSurface
        require(isinstance(carrier, (PlaneNode, ConeNode)) and (not isinstance(carrier, ConeNode) or carrier.SineAngle == 0),
                "Unsupported revolve face carrier")
        mapped = only((candidate.id for candidate in brep.faces if isinstance(surfaces[candidate.surface_id], kind)
                       and len(candidate.loop_ids) == 1
                       and {coedges[value].edge_id for value in loops[candidate.loop_ids[0]].coedge_ids} == edge_ids),
                      "matching face boundary incidence and surface family")
        faces[index] = mapped
    require(len(faces) == len(set(faces.values())) == len(brep.faces), "Face map is not bijective")
    return {"vertices": vertices, "edges": edges, "faces": faces}


def validate_links(graph):
    groups = {name: {node.id: node for node in graph[name]} for name in (
        "support_planes", "sketches", "selections", "feature_timeline", "parameters", "bodies", "materials"
    )}
    require(all(len(items) == len(graph[name]) for name, items in groups.items()), "Neutral identities are duplicated")
    identities = {name: set(items) for name, items in groups.items()}
    orders = {feature.id: feature.order for feature in graph["feature_timeline"]}
    step_errors = [error for feature in graph["feature_timeline"]
                   for error in GetStepErrors(feature, orders, identities)]
    require(not step_errors, f"Neutral references do not close: {step_errors}")
    points = {}
    for sketch in graph["sketches"]:
        require(sketch.support_plane_id in groups["support_planes"], "Neutral sketch plane is unbound")
        entities = {entity.id: entity for entity in sketch.entities}
        require(len(entities) == len(sketch.entities), "Neutral sketch entity identities are duplicated")
        for entity in sketch.entities:
            if entity.kind is GeometryKind.KPoint:
                points[(sketch.id, entity.id)] = entity
            else:
                require(set(entity.attributes["fusion.endpoint_ids"]) <= set(entities),
                        "Neutral sketch line endpoint identities are unbound")
        require(all(set(loop) <= set(entities) for loop in sketch.closed_profile_entity_ids),
                "Neutral sketch profile identity is unbound")
    for selection in graph["selections"]:
        path = selection.path
        if path[0].entity_kind == "feature":
            require(path[0].entity_id in groups["feature_timeline"]
                    and selection.query["ordered_point_selection_ids"] ==
                    groups["feature_timeline"][path[0].entity_id].selection_ids,
                    "Neutral axis ordered point links disagree with the construction feature")
        elif len(path) == 2:
            point = points.get((path[0].entity_id, path[1].entity_id))
            require(point is not None and selection.point == SpaceVector(point.geometry.point.x, point.geometry.point.y, 0.0),
                    "Neutral axis selection does not resolve its saved sketch point")
        else:
            sketch = groups["sketches"][path[0].entity_id]
            require(set(selection.query["fusion.native_recipe_entity_ids"]) ==
                    set(only(sketch.closed_profile_entity_ids, "selected profile loop")),
                    "Neutral profile selection does not match the sketch profile")
    for body in graph["bodies"]:
        require(body.id in groups["feature_timeline"][body.final_feature_id].OutputBodyIds
                and body.material_id in groups["materials"], "Neutral body output or material owner is unbound")
    require(not graph["brep"].validate(frozenset(groups["bodies"])), "Neutral analytic shape is invalid")


def project(payload):
    proof = prove_archive(payload)
    model = ReadDocument(payload)
    graph = BuildGraph(model)
    component = graph.OneClass("FusionComponent")
    _, (support_feature, axis_feature, profile_feature, revolve) = OrderedFeatures(graph, component)
    _, support, support_plane, _ = project_sketch(graph, component, support_feature, 0)
    native, sketch, plane, lines = project_sketch(graph, component, profile_feature, 4)
    sketch, profile_pick, profile_ids, profile_lines = project_profile(graph, model, revolve, sketch, native, lines)
    parameters = project_angles(graph, component, revolve, proof)
    points, axis, anchor, direction = project_axis(graph, axis_feature, revolve, support, proof)
    along, against = parameters
    definition = AngularRevolve(axis.id, along.id, anchor, direction, "two_sided", against.id)
    design = graph.ResolveId(proof["body"]["design_body"])
    steps = (
        FeatureStep(support_feature.Identity, support.name, FeatureKind.KReference, 0, sketch_id=support.id,
                    provenance=origin(support_feature)),
        FeatureStep(axis_feature.Identity, axis.name, FeatureKind.KReference, 1, (support_feature.Identity,),
                    selection_ids=tuple(point.id for point in points), provenance=origin(axis_feature)),
        FeatureStep(profile_feature.Identity, sketch.name, FeatureKind.KReference, 2, sketch_id=sketch.id,
                    provenance=origin(profile_feature)),
        FeatureStep(revolve.Identity, revolve.Fields["featureUserName"], FeatureKind.KRevolution, 3,
                    (axis_feature.Identity, profile_feature.Identity), sketch.id, (along.id, against.id),
                    BooleanOp.KCreate, definition, (axis.id, profile_pick.id), provenance=origin(revolve),
                    attributes={"fusion.profile_entity_ids": profile_ids}, OutputBodyIds=(design.Identity,)),
    )
    selections = (*points, axis, profile_pick)
    by_parameter = {value.id: value for value in parameters}
    errors = GetAngleRevErrs(steps[-1], definition, {value.id: value for value in selections}, by_parameter)
    require(not errors, f"Neutral revolve reference or angle validation failed: {errors}")
    interval = ReadAngleSpan(definition, by_parameter)
    brep, volume, area, bounds = BuildRevGeom(design.Identity, steps[-1], definition, interval, sketch, plane.transform)
    meridian, radial = ReadMeridian(plane.transform, profile_lines, anchor, direction)
    centroid, inertia, cross_terms = moments(meridian, anchor, direction, radial, *interval, volume)
    cache = ObjectFields(design.Fields["cache"])
    require(close(xyz(definition.AxisDirection), proof["axis"]["direction"]), "Neutral geometry reversed the selected axis")
    require(all(abs(saved - calculated / 100000) <= max(1e-8, abs(saved) * 1e-6)
                for key, tensor in (("moi", inertia), ("moiOffDiag", cross_terms))
                for saved, calculated in zip(PointCoords(cache[key]), tensor, strict=True)),
            "Neutral analytic world inertia disagrees with saved ASM body cache")
    live = ReadDualLive(model.Bodies[0].History, proof["body"]["state"])
    topology = compare_topology(brep, live)
    material = ReadMaterial(graph, SimpleNamespace(BodyNode=design), model)
    body = DesignBody(design.Identity, design.Fields["userName"], revolve.Identity,
                      TopologyCounts(1, len(brep.shells), len(brep.faces), len(brep.edges), len(brep.vertices),
                                     volume, area, bounds, True),
                      material.id, provenance=origin(design),
                      attributes={"fusion.saved_history_handle": proof["body"]["handle"]})
    graph_value = {"support_planes": (support_plane, plane), "sketches": (support, sketch),
                   "selections": selections, "feature_timeline": steps, "parameters": parameters,
                   "bodies": (body,), "brep": brep, "materials": (material,)}
    validate_links(graph_value)
    return graph_value, interval, centroid, topology


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    parser.add_argument("--discovery-only", action="store_true")
    args = parser.parse_args()
    campaign = checkout / "re/Fusion/UnequalAxis20261127"
    rows = []
    for path, case, observation, phase, payload, _, _ in rows_from(campaign):
        held = case["id"].startswith("holdout")
        if held and args.discovery_only:
            continue
        graph, interval, centroid, topology = project(payload)
        feature = graph["feature_timeline"][-1]
        topology_summary = graph["bodies"][0].topology
        compare = {
            "angle_interval_radians": close(interval, (-observation["second"], observation["first"])),
            "ordered_angle_literals": all(param.name == native["name"] and param.expression.source == native["expression"]
                                          and param.attributes["native_name"] == native["role"] and close((param.value.value,), (native["value"],))
                                          for param, native in zip(graph["parameters"], observation["parameters"], strict=True)),
            "axis_origin": close(xyz(feature.definition.AxisOrigin), tuple(value * 10 for value in observation["axis"]["origin_cm"])),
            "axis_direction": close(xyz(feature.definition.AxisDirection), observation["axis"]["direction"]),
            "volume": close((topology_summary.volume / 1000,), (observation["volume_cm3"],)),
            "area": close((topology_summary.surface_area / 100,), (observation["area_cm2"],)),
            "centroid": close(tuple(value / 10 for value in centroid), observation["center_cm"]),
            "bounds": all(close(tuple(value / 10 for value in xyz(actual)), expected)
                          for actual, expected in zip((topology_summary.bounding_box.minimum, topology_summary.bounding_box.maximum),
                                                      observation["bounds_cm"], strict=True)),
            "timeline": [step.name for step in graph["feature_timeline"]] == [row["name"] for row in observation["timeline"]],
            "source_operation": feature.operation is BooleanOp.KCreate and observation["operation"] == 3 and observation["solid"] is True,
            "neutral_json_roundtrip": LoadJson(DumpJson(graph)) == graph,
        }
        require(all(compare.values()), f"{path.name} neutral comparison failed: {[item for item, passed in compare.items() if not passed]}")
        rows.append({"source": path.name, "source_sha256": sha256(payload).hexdigest(),
                     "holdout": held, "stage": phase, "checks": compare,
                     "sweep_interval_radians": interval, "vertex_edge_face_correspondence": topology,
                     "material": {"name": graph["materials"][0].name, "id": graph["materials"][0].id},
                     "neutral_graph_sha256": sha256(DumpJson(graph).encode()).hexdigest()})
    report = {
        "proof_scope": "research subgraph only",
        "projection_source_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
        "counts": {"archives": len(rows), "archived_crosschecks": sum(len(row["checks"]) for row in rows),
                   "holdout_archives": sum(row["holdout"] for row in rows)},
        "gaps": [
            "The construction axis is a reference feature with ordered linked point selections; a portable typed TwoPoints construction feature and editable target regeneration remain open.",
            "The analytic topology is bijected to native vertex positions, endpoint edges, face incidences, and carrier families. Native coedge orientation, trim and surface parameterization, and tag-to-selection lifetime semantics still need independent correspondence.",
            "Full inertia matches saved body cache components. Independent native API inertia and per-stage material observations were absent.",
            "Effective physical material and appearance use the existing typed package helper. Scene state and full material ownership lifecycle remain outside this research subgraph.",
        ],
        "rows": rows,
    }
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(report["counts"], sort_keys=True))


if __name__ == "__main__":
    main()
