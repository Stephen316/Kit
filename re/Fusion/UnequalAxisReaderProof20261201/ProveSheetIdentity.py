"""Prove saved sheet semantics and persisted native body and face identities for the unequal revolve corpus."""

import argparse
from collections import Counter
from dataclasses import replace
from hashlib import sha256
import json
from math import cos, dist, sin
from pathlib import Path
import sys
from types import SimpleNamespace
from uuid import UUID

checkout = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(checkout / "src"), str(checkout / "re/Fusion/Study")]

from convert.adapters.Fusion.Native.Circular.DualSides.ReadDualLive import ReadDualLive
from convert.adapters.Fusion.Native.Circular.DualSnapshots.BodyClosure import BodyClosure
from convert.adapters.Fusion.Native.Circular.Snapshots.SnapFaces import BodyFaces
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphChecks import LinkedNodes, RequireFields, ResolveField
from convert.adapters.Fusion.Native.Graph.GraphValues import MappingItems, ObjectFields, SeriesItems
from convert.adapters.Fusion.Native.Graph.OrderedFeatures import OrderedFeatures
from convert.adapters.Fusion.Native.Rectangle.CurveTags import SketchTag
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.SketchAttrib import SketchAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.TagAttrib import TagAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.TimeAttrib import TimeAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.BodyNode import BodyNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.CoedgeNode import CoedgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EdgeNode import EdgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.StraightNode import StraightNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.VertexNode import VertexNode
from convert.Formats.Fusion.BrepCodec.Models.FeatureTag import FeatureTag
from convert.Formats.Fusion.BrepCodec.Models.SketchLink import SketchLink
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from interchange.brep.Curves.BrepCurves import CircleCurve
from interchange.geometry.Models.GeometryCurves import LineGeometry
from interchange.geometry.Models.VectorSpace import SpaceVector
from Counterexamples import change_field
from ProveTrims import add, cross, dot, encode_control, mul, mutate, point, prove_archive, prove_straight, sub, transfer_maps, unit
from ProjectNeutral import xyz
from ReadProof import close, only, require
from RunProof import rows_from

LENGTH_MM = 1e-7


def line_geometry(graph):
    feature = graph["feature_timeline"][-1]
    sketch = only((value for value in graph["sketches"] if value.id == feature.sketch_id), "revolve source sketch")
    selected = only(sketch.closed_profile_entity_ids, "source profile loop")
    lookup = {value.id: value for value in sketch.entities}
    result = {}
    for identity in selected:
        entity = lookup[identity]
        geometry = entity.geometry
        require(isinstance(geometry, LineGeometry), "Source profile requires straight curves")
        result[entity.attributes["fusion.curve_tag"]] = (
            entity.id, (geometry.start.x, geometry.start.y, 0), (geometry.end.x, geometry.end.y, 0)
        )
    require(len(result) == len(selected) == 4, "Source curves have duplicate native tags")
    return result


def sketch_attrib(state, index, direction):
    owner = state.Entities[index]
    attr = state.Entities[owner.Prefix.Attribute]
    require(owner.Prefix.Attribute >= 0 and isinstance(attr, SketchAttrib)
            and attr.Links.OwnerRef == index and attr.Links.NextAttrib == attr.Links.PriorAttrib == -1,
            "Sheet attribution has another owner or a hidden attribute chain")
    tag = attr.SourceLink.PrimaryId
    require(attr.SourceLink == SketchLink(tag, 0, direction, 1, 1), "Unsupported sheet sketch-tag direction or split")
    return tag


def cyclic(left, right):
    return len(left) == len(right) and any(left == right[index:] + right[:index] for index in range(len(right)))


def prove_sheet(state, root, profile, source):
    body = state.Entities[root]
    face = only(BodyFaces(state, body), "sheet face")
    role = "profile" if face.DoubleSided else "sketch"
    require(role == profile and not face.Reversed
            and face.Contained is (False if profile == "profile" else None), "Unexpected sheet surface role or sense")
    closure = set(BodyClosure(state, root))
    expected = {"BodyNode": 1, "LumpNode": 1, "ShellNode": 1, "FaceNode": 1, "PlaneNode": 1,
                "LoopNode": 1, "CoedgeNode": 4, "EdgeNode": 4, "StraightNode": 4,
                "PointNode": 4, "VertexNode": 4, "SketchAttrib": 8}
    require(Counter(type(state.Entities[index]).__name__ for index in closure) == expected,
            "Sheet has unaccounted cached geometry or references")
    surface = state.Entities[face.Surface]
    require(isinstance(surface, PlaneNode) and not surface.ReversedV
            and close(surface.Normal, (0.0, 0.0, 1.0))
            and close(surface.ReferenceAxis, (1.0, 0.0, 0.0))
            and close((surface.OriginCm[2],), (0.0,))
            and all(getattr(surface, field) is None for field in ("ULower", "UUpper", "VLower", "VUpper")),
            "Sheet plane is outside the saved source XY frame")
    loop = state.Entities[face.FirstLoop]
    start = loop.FirstCoedge
    use_index = start
    seen = set()
    traces = []
    while use_index not in seen:
        seen.add(use_index)
        use = state.Entities[use_index]
        require(isinstance(use, CoedgeNode) and use.Partner == use.Pcurve == -1 and not use.Reversed
                and use.OwnerLoop == face.FirstLoop and state.Entities[use.NextCoedge].PriorCoedge == use_index,
                "Sheet coedge is not a reciprocal open use of the source loop")
        tag = sketch_attrib(state, use_index, 0)
        require(tag == sketch_attrib(state, use.EdgeRef, 1) and tag in source,
                "Sheet edge and coedge must name the same selected source curve")
        edge = state.Entities[use.EdgeRef]
        carrier = state.Entities[edge.CurveRef]
        require(isinstance(edge, EdgeNode) and isinstance(carrier, StraightNode)
                and edge.OwnerCoedge == use_index and not edge.Reversed and edge.StartParam < edge.EndParam,
                "Unsupported reciprocal sheet EDGE or carrier orientation")
        source_id, first, second = source[tag]
        require(dist(first, point(state, edge.StartVertex)) <= LENGTH_MM
                and dist(second, point(state, edge.EndVertex)) <= LENGTH_MM,
                "Sheet attribution resolves a different source segment or direction")
        segment = SimpleNamespace(origin=SpaceVector(*first), direction=SpaceVector(*unit(sub(second, first))))
        bounds = (edge.StartParam, edge.EndParam)
        require(carrier.LowerBound is not None and carrier.UpperBound is not None
                and close((carrier.LowerBound, carrier.UpperBound), bounds),
                "Sheet bounded carrier interval differs from its owned EDGE trim")
        prove_straight(replace(carrier, LowerBound=None, UpperBound=None), segment, bounds, (0, dist(first, second)))
        for index in (edge.StartVertex, edge.EndVertex):
            vertex = state.Entities[index]
            owner = state.Entities[vertex.OwnerEdge]
            require(isinstance(vertex, VertexNode) and vertex.OwnerEdge in closure
                    and isinstance(owner, EdgeNode) and index in (owner.StartVertex, owner.EndVertex),
                    "Sheet endpoint has another owning edge")
        traces.append((tag, source_id, edge.StartVertex, edge.EndVertex))
        use_index = use.NextCoedge
    require(use_index == start and len(traces) == len(seen) == 4
            and cyclic(tuple(row[0] for row in traces), tuple(source))
            and all(row[3] == next_row[2] for row, next_row in zip(traces, traces[1:] + traces[:1], strict=True)),
            "Sheet source ordering is not one closed directed rectangle")
    return {"role": role, "root": root, "ordered_source_curve_tags": [entry[0] for entry in traces]}, closure


def rotate_back(point, anchor, axis, theta):
    vector = sub(point, anchor)
    return add(anchor, add(add(mul(vector, cos(theta)), mul(cross(axis, vector), sin(theta))),
                           mul(axis, dot(axis, vector) * (1 - cos(theta)))))


def expected_roles(graph, source):
    shape = graph["brep"]
    feature = graph["feature_timeline"][-1]
    definition = feature.definition
    anchor, axis = xyz(definition.AxisOrigin), xyz(definition.AxisDirection)
    curve_map = {curve.id: curve for curve in shape.curves}
    arcs = [edge for edge in shape.edges if isinstance(curve_map[edge.curve_id], CircleCurve)]
    start = {edge.start_vertex_id for edge in arcs}
    end = {edge.end_vertex_id for edge in arcs}
    angle = only(set(edge.start_parameter for edge in arcs), "first sweep angle")
    require(len(start) == len(end) == 4 and not start.intersection(end), "Analytic orbit roles are ambiguous")
    vertices = {vertex.id: xyz(vertex.point) for vertex in shape.vertices}
    edges = {edge.id: edge for edge in shape.edges}
    loops = {loop.id: loop for loop in shape.loops}
    coedges = {use.id: use for use in shape.coedges}
    result = {}
    for face in shape.faces:
        boundary = [edges[coedges[identity].edge_id] for identity in loops[only(face.loop_ids, "analytic trim loop")].coedge_ids]
        endpoints = {vertex for edge in boundary for vertex in (edge.start_vertex_id, edge.end_vertex_id)}
        if endpoints == start:
            result[face.id] = ("start", None)
        elif endpoints == end:
            result[face.id] = ("end", None)
        else:
            edge = only((edge for edge in boundary if {edge.start_vertex_id, edge.end_vertex_id} <= start),
                        "side face generated from a start meridian edge")
            first, second = [rotate_back(vertices[identity], anchor, axis, -angle)
                             for identity in (edge.start_vertex_id, edge.end_vertex_id)]
            match = only((tag for tag, (_, head, tail) in source.items()
                          if (dist(first, head) <= LENGTH_MM and dist(second, tail) <= LENGTH_MM)
                          or (dist(first, tail) <= LENGTH_MM and dist(second, head) <= LENGTH_MM)),
                         "source sketch line swept by this side face")
            result[face.id] = ("side", match)
    require(Counter(role for role, _ in result.values()) == {"start": 1, "end": 1, "side": 4},
            "Analytic role inventory leaves unexplained solid faces")
    return result


def persistent_binding(model, source):
    graph = BuildGraph(model)
    component = graph.OneClass("FusionComponent")
    fragment, features = OrderedFeatures(graph, component)
    revolve = features[-1]
    manager = ResolveField(graph, fragment, "rFeatureIdManager", "DcFeatureIdManager")
    require(graph.Resolve(manager.Fields["rOwnerFragment"]) == fragment
            and not SeriesItems(manager.Fields["obsoleteFeatureIds"]), "Feature allocator belongs to another or obsolete fragment")
    forward = MappingItems(manager.Fields["featureIdMap"])
    reverse = MappingItems(manager.Fields["enetityIdMap"])
    forward_rows = {(row.First, row.Second) for row in forward}
    reverse_rows = {(operation, row.First) for row in reverse for operation in SeriesItems(row.Second)}
    require(forward_rows == reverse_rows and len(forward_rows) == len(forward) == len(reverse) == 4
            and {target for _, target in forward_rows} == {feature.ObjectId for feature in features}
            and len({operation for operation, _ in forward_rows}) == 4,
            "Feature allocation maps do not reciprocally identify the native timeline")
    operation = only((operation for operation, owner in forward_rows if owner == revolve.ObjectId), "revolve operation identity")
    table = ResolveField(graph, revolve, "rProgenitorTable", "ProgenitorTable")
    rows = SeriesItems(table.Fields["ProgenitorTagVec"])
    require(len(rows) == 5 and len({row.Second for row in rows}) == 5
            and len({graph.Resolve(row.First).Identity for row in rows}) == 5,
            "Progenitor identities are not unique")
    body_row = only((row for row in rows if graph.Resolve(row.First).ClassName == "BodyProgenitor"), "body progenitor")
    body = graph.OneClass("Body")
    dcbody = only(LinkedNodes(graph, revolve, "dcBodies"), "revolve body node")
    progenitor = graph.Resolve(body_row.First)
    body_uuid = body.Fields["persistentId"]
    require(progenitor.Fields["bodyUuid"] == dcbody.Fields["bodyUuid"] == body_uuid
            and graph.Resolve(dcbody.Fields["rBody"]) == body
            and graph.Resolve(dcbody.Fields["rOwnFeature"]) == revolve,
            "Body UUID is not reciprocal in the design, revolve, and progenitor")
    RequireFields(progenitor, {"alternativeProgenitor": None, "rRefBodyOfTagInherit": None,
                              "shareTargetBodyAddress": False, "centerOrder": 0})
    asset_uuid = model.Asset.AssetId
    require(UUID(asset_uuid).int != 0 and UUID(body_uuid).int != 0, "Invalid persistent asset or body UUID")
    side_tags = {}
    tag_order = tuple(source)
    for row in rows:
        if row == body_row:
            continue
        node = graph.Resolve(row.First)
        require(node.ClassName == "SketchCurveProgenitor", "Unexpected revolve side progenitor type")
        recipe = ResolveField(graph, node, "rRecipe", "SketchCurveRecipe")
        data = ObjectFields(recipe.Fields["profileEdgeTagData"])
        require(data["version"] == 0, "Unsupported selected side progenitor recipe")
        tag = SketchTag(only(SeriesItems(data["sketchTags"]), "side witness source tag"), 1)
        require(tag in source, "Side progenitor does not name a selected sketch curve")
        position = tag_order.index(tag)
        require(SeriesItems(data["startAdjacentPrimaryTagIds"]) == (tag_order[position - 1],)
                and SeriesItems(data["endAdjacentPrimaryTagIds"]) == (tag_order[(position + 1) % 4],),
                "Side progenitor adjacency does not close the selected profile")
        side_tags[str(row.Second)] = tag
    occurrence = only(MappingItems(progenitor.Fields["featureTagOccMap"]), "body feature occurrence")
    data = ObjectFields(occurrence.First)
    packed = bytes(SeriesItems(data["facePrimIdData"]))
    offsets = SeriesItems(data["facePrimIdOffsets"])
    require(occurrence.Second == 1 and data["primary"] is False and data["operationId"] == operation
            and len(offsets) == 5 and offsets[0] == 0 and offsets[-1] == len(packed)
            and all(first < second for first, second in zip(offsets, offsets[1:])),
            "Body occurrence framing disagrees with the source operation")
    keys = [packed[first:second].decode("ascii") for first, second in zip(offsets, offsets[1:])]
    require(set(keys) == set(side_tags) and len(set(side_tags.values())) == 4,
            "Body occurrence and side recipe do not identify the same source face keys")
    return {"asset_uuid": asset_uuid, "body_uuid": body_uuid, "operation": operation,
            "body_recipe_key": body_row.Second, "side_tags": side_tags}


def native_face_ids(state, maps, binding, roles):
    rows = {}
    for ordinal, identity in maps["faces"].items():
        face = state.Entities[ordinal]
        tag = state.Entities[face.Prefix.Attribute]
        require(face.Prefix.Attribute >= 0 and isinstance(tag, TagAttrib)
                and tag.Links.OwnerRef == ordinal and tag.Links.PriorAttrib == tag.Links.NextAttrib == -1,
                "Face tag does not reciprocally identify the exact trim owner")
        group = only(tag.Groups, "saved face tag group")
        require(group == FeatureTag(group.PrimaryId, (binding["operation"],)),
                "Face belongs to another native operation or has extra naming roles")
        role, source_tag = roles[identity]
        named = str({"start": 1, "end": 2}[role]) if role != "side" else             only((key for key, tag in binding["side_tags"].items() if tag == source_tag), "face recipe key for this source curve")
        require(group.PrimaryId == named, "Persistent face key disagrees with the source curve or sweep side")
        rows[group.PrimaryId] = (role, source_tag)
    require(len(rows) == 6, "Native persistent face keys are duplicated")
    return rows


def prove_lifecycle(model, graph, saved, solid, maps, source):
    binding = persistent_binding(model, source)
    roles = expected_roles(graph, source)
    saved_faces = native_face_ids(saved, maps, binding, roles)
    history = model.Bodies[0].History
    active = ReadDualLive(history, history.Stream.CurrentStateId)
    root = only((index for index, value in enumerate(active.Entities) if isinstance(value, BodyNode)), "active body")
    active_maps = transfer_maps(saved, solid, active, root, maps)
    require(native_face_ids(active, active_maps, binding, roles) == saved_faces,
            "Active journal and saved face identities differ")
    body = active.Entities[root]
    timestamp = active.Entities[body.Prefix.Attribute]
    require(isinstance(timestamp, TimeAttrib) and timestamp.Links.OwnerRef == root
            and timestamp.Links.PriorAttrib == -1, "Active journal BODY lacks its timestamp owner")
    tag = active.Entities[timestamp.Links.NextAttrib]
    require(isinstance(tag, TagAttrib) and tag.Links.OwnerRef == root
            and tag.Links.PriorAttrib == body.Prefix.Attribute and tag.Links.NextAttrib == -1
            and tag.Groups == (FeatureTag(str(binding["operation"]), (), binding["body_recipe_key"]),),
            "Active journal BODY tag does not bind operation and body progenitor")
    require(saved.Entities[solid].Prefix.Attribute == -1, "Snapshot unexpectedly retains an active body tag")
    binding["faces"] = saved_faces
    occurrence = {"body_handle": body.Prefix.EntityTag,
                  "history_current_state": history.Stream.CurrentStateId,
                  "history_previous_state": history.States[history.Stream.InitialNode].StateId}
    return binding, occurrence


def verify(payload):
    graph, model, solid, maps, _, _ = prove_archive(payload)
    source = line_geometry(graph)
    snapshot = model.Snapshots[0].Snapshot
    root_by_role = {}
    reached = set(BodyClosure(snapshot, solid))
    for root, node in enumerate(snapshot.Entities):
        if not isinstance(node, BodyNode) or root == solid:
            continue
        face = only(BodyFaces(snapshot, node), "non-solid cached body face")
        role = "profile" if face.DoubleSided else "sketch"
        require(role not in root_by_role, "Saved profile and sketch roles are not distinct")
        row, closure = prove_sheet(snapshot, root, role, source)
        require(not reached & closure, "Cached sheet entities overlap another body")
        reached.update(closure)
        root_by_role[role] = row
    require(set(root_by_role) == {"profile", "sketch"} and reached == set(range(1, len(snapshot.Entities))),
            "Saved profile and sketch sheets leave unexplained entities")
    neutral_body, = graph["bodies"]
    native = BuildGraph(model)
    serializer = native.OneClass("BRepSerializer")
    cache = ResolveField(native, serializer, "topEntityPIDGenerator", "PassiveIdGenerator")
    scanned = SeriesItems(cache.Fields["scanOrderIndex"])
    root_ordinals = tuple(index for index, value in enumerate(snapshot.Entities) if isinstance(value, BodyNode))
    require(len(scanned) == len(root_ordinals) == 3, "Passive root allocation differs from complete snapshot")
    passive_ids = dict(zip(root_ordinals, scanned, strict=True))
    for row in root_by_role.values():
        row["passive_id"] = passive_ids[row["root"]]
    identity, occurrence = prove_lifecycle(model, graph, snapshot, solid, maps, source)
    return graph, model, solid, maps, source, root_by_role, identity, occurrence, neutral_body.topology.volume


def controls(payload):
    graph, model, solid, maps, source, sheets, binding, _, _ = verify(payload)
    state = model.Snapshots[0].Snapshot
    root = sheets["profile"]["root"]
    attrs = [i for i in BodyClosure(state, root) if isinstance(state.Entities[i], SketchAttrib)
             and isinstance(state.Entities[state.Entities[i].Links.OwnerRef], CoedgeNode)]
    selected = attrs[0]
    sheet_edge = state.Entities[state.Entities[state.Entities[selected].Links.OwnerRef].EdgeRef]
    carrier_index = sheet_edge.CurveRef
    other = state.Entities[attrs[1]].SourceLink.PrimaryId
    labels = [state.Entities[i].Prefix.Attribute for i in maps["faces"]][:2]
    first, second = labels
    role_table = expected_roles(graph, source)
    prove_results = []
    def bad_attrib(values):
        return mutate(values, selected, SourceLink=replace(values[selected].SourceLink, PrimaryId=other))
    def bad_face_pair(values):
        group = values[first].Groups
        mutate(values, first, Groups=values[second].Groups)
        return mutate(values, second, Groups=group)
    for name, transform, check, message in (
        ("wrong_sheet_source_curve", bad_attrib, lambda saved: prove_sheet(saved, root, "profile", source),
         "Sheet edge and coedge must name the same selected source curve"),
        ("detached_sheet_carrier_bound",
         lambda values: mutate(values, carrier_index, UpperBound=values[carrier_index].UpperBound + 0.02),
         lambda saved: prove_sheet(saved, root, "profile", source),
         "Sheet bounded carrier interval differs from its owned EDGE trim"),
        ("exchanged_face_names", bad_face_pair, lambda saved: native_face_ids(saved, maps, binding, role_table),
         "Persistent face key disagrees with the source curve or sweep side"),
    ):
        archive, saved = encode_control(model, transform)
        try:
            check(saved)
        except ValueError as error:
            require(str(error) == message, f"Counterexample {name} refused outside its identity rule: {error}")
            prove_results.append({"case": name, "archive_sha256": sha256(archive).hexdigest(), "diagnostic": message})
        else:
            raise ValueError(f"Unrefused counterexample {name}")
    native = BuildGraph(model)
    node = native.OneClass("BodyProgenitor")
    changed = change_field(model, node, "bodyUuid", model.Asset.AssetId)
    archive = EmitParsed(changed)
    try:
        persistent_binding(ReadDocument(archive), source)
    except ValueError as error:
        require(str(error) == "Body UUID is not reciprocal in the design, revolve, and progenitor",
                f"Counterexample wrong_body_uuid refused outside identity rule: {error}")
        prove_results.append({"case": "wrong_body_uuid", "archive_sha256": sha256(archive).hexdigest(), "diagnostic": str(error)})
    else:
        raise ValueError("Unrefused counterexample wrong_body_uuid")
    return prove_results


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
        _, _, _, _, _, sheets, identity, occurrence, volume = verify(payload)
        require(close((volume / 1000,), (observation["volume_cm3"],)) and observation["body_count"] == 1,
                "Identity-bearing result solid differs from independent source measurement")
        rows.append({"archive": path.name, "archive_sha256": sha256(payload).hexdigest(), "case": case["id"],
                     "stage": phase, "holdout": held, "sheet_attribution": sheets,
                     "identity": identity, "history_occurrence": occurrence})
    grouped = {}
    for row in rows:
        if not row["case"].startswith("control"):
            grouped.setdefault(row["case"], []).append(row)
    stages = ("baseline", "edit_first", "edit_second", "restore_second")
    for case, observations in grouped.items():
        stage_map = {row["stage"]: row for row in observations}
        require(set(stage_map) == set(stages) and len(observations) == 4
                and all(row["identity"] == observations[0]["identity"] for row in observations),
                f"{case} lacks bounded persistent identity through both edits and restoration")
        occurrences = [stage_map[stage]["history_occurrence"] for stage in stages]
        handles = [value["body_handle"] for value in occurrences]
        states = [value["history_current_state"] for value in occurrences]
        predecessors = {value["history_previous_state"] for value in occurrences}
        require(handles == sorted(set(handles)) and states == sorted(set(states)) and len(predecessors) == 1
                and only(predecessors, "pre-revolve state") < states[0],
                f"{case} does not retain distinct ordered history occurrences under the persistent identity")
    asset_pairs = {(observations[0]["identity"]["asset_uuid"], observations[0]["identity"]["body_uuid"])
                   for observations in grouped.values()}
    require(len(asset_pairs) == len(grouped), "Unrelated cases share a purported persistent asset/body key")
    negative = controls((campaign / "Native/baseline.f3d").read_bytes())
    totals = {"archives": len(rows), "holdout_archives": sum(row["holdout"] for row in rows),
              "saved_sheets": 2 * len(rows), "sheet_uses": 8 * len(rows), "sheet_attributions": 16 * len(rows),
              "correlated_faces": 6 * len(rows), "persistent_lifecycle_groups": len(grouped),
              "changed_handle_and_state_occurrences": 3 * len(grouped), "encoded_refusals": len(negative)}
    report = {"proof_source_sha256": sha256(Path(__file__).read_bytes()).hexdigest(),
              "confidence": {"typed_sheet_source_and_geometry": "confirmed",
                             "body_feature_face_keys_in_witnessed_saved_lifecycle": "confirmed",
                             "body_handles_and_terminal_state_ids_as_persistent_keys": "refuted",
                             "kernel_entity_identity_across_topology_changes_or_fresh_processes": "partial"},
              "remaining": ["No recorded native API measurement uses Design.findEntityByToken to resolve each face across native edits and fresh processes.",
                            "Broader kernel identity, changed profile topology and explicit placed or curved sheets are outside this source proof.",
                            "Existing point provider-prefix refusals, public admission and native writer guards remain unchanged."],
              "totals": totals, "rows": rows, "encoded_controls": negative}
    args.report.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n", encoding="utf-8", newline="\n")
    print(json.dumps(totals, sort_keys=True))


if __name__ == "__main__":
    main()
