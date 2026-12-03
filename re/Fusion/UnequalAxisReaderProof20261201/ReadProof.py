"""Black-box source identity proof for the bounded unequal TwoPoints revolve campaign."""

from collections import Counter
from hashlib import sha256
from io import BytesIO
from math import hypot, isclose
from zipfile import ZipFile

from convert.adapters.Fusion.Native.Circular.DualSides.ReadDualLive import ReadDualLive
from convert.adapters.Fusion.Native.Circular.DualSnapshots.BodyClosure import BodyClosure
from convert.adapters.Fusion.Native.Circular.DualSnapshots.CanonicalBody import CanonicalBody
from convert.adapters.Fusion.Native.Circular.DualSnapshots.CheckSnapHead import CheckSnapHead
from convert.adapters.Fusion.Native.Circular.DualSnapshots.ReadCacheId import ReadCacheId
from convert.adapters.Fusion.Native.Circular.Snapshots.SnapFaces import BodyFaces
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphChecks import LinkedNodes, RequireFields, ResolveField
from convert.adapters.Fusion.Native.Graph.GraphValues import CheckIdentity, MappingItems, NumberValue, ObjectFields, PointCoords, SeriesItems
from convert.adapters.Fusion.Native.Graph.OrderedFeatures import OrderedFeatures
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.BodyNode import BodyNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.CoedgeNode import CoedgeNode
from convert.Formats.Fusion.BrepCodec.Journal.JournalModel import JournalModel
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import GeometryState
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from convert.Formats.Fusion.Topology.AsmEdge.AsmPrism import ReadAsmBody
from convert.Formats.Fusion.Topology.AsmEdge.AsmTable import ReadAsmTable
from fusion_metadata import design_records


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def close(actual, expected):
    return len(actual) == len(expected) and all(
        isclose(first, second, rel_tol=1e-9, abs_tol=1e-8)
        for first, second in zip(actual, expected, strict=True)
    )


def only(items, label):
    values = tuple(items)
    require(len(values) == 1, f"Expected one {label}")
    return values[0]


def check_owner(graph, node, feature, geometry_update=True):
    RequireFields(node, {"isActive": True, "isEdited": False, "isEliminated": False})
    update = ResolveField(graph, node, "rDynamicUpdateData", "DynamicUpdateData")
    RequireFields(update, {"isBodyOK": geometry_update, "isPredecessorOK": geometry_update})
    require(graph.Resolve(update.Fields["rOwnerNode"]) == node
            and graph.Resolve(node.Fields["rParentFeature"]) == feature
            and node.Fields["rParent"] == feature.Fields["rParent"],
            "Provider or reference has another feature or update owner")


def check_scope(node, asset, component):
    require(ObjectFields(node.Fields["rScope"]) == {
        "assetId": asset, "scopeEntityIdentifier": component.Fields["persistentId"],
        "segmentId": component.SegmentId, "scopeIdType": 2,
    }, "Selected reference has another asset or component scope")


def point_tag(point):
    tags = tuple(field.Value for field in point.Frame.Metadata or () if field.FieldName == "pt_tag")
    return only(tags, "native point tag")


def check_prefix(provider, raw):
    prefix = raw[:23]
    require(len(raw) == 178 and len(prefix) == 23 and prefix[:2] == bytes(2)
            and prefix[6:] == bytes(17), "DRPoint lies outside the observed prefix layout")
    index = int.from_bytes(prefix[2:6], "little", signed=True)
    require(type(provider.Fields["boundingboxIndex"]) is int
            and index == provider.Fields["boundingboxIndex"],
            "DRPoint bytes do not match the typed boundingboxIndex field")
    return prefix.hex(), index


def selected_point(graph, provider, feature, sketch, component, asset, raw):
    require(provider.ClassName == "DRPoint", "Axis vector has a nonpoint provider")
    RequireFields(provider, {"refType": 10, "pickPtParam": None})
    check_owner(graph, provider, feature)
    prefix, index = check_prefix(provider, raw)
    reference = only(LinkedNodes(graph, provider, "dataRefs"), "owned point reference")
    require(reference.ClassName == "EntityDataRef", "Axis point reference class differs")
    check_owner(graph, reference, feature)
    check_scope(reference, asset, component)
    recipe = ResolveField(graph, reference, "rRecipe", "SketchEntityRecipe")
    require(graph.ResolveId(recipe.Fields["sketchId"]) == sketch,
            "Point recipe selects another sketch")
    point = only((node for node in LinkedNodes(graph, sketch, "children")
                  if node.ClassName == "Point3D" and point_tag(node) == recipe.Fields["tag"]),
                 "sketch point selected by its native tag")
    RequireFields(point, {"isOrigin": False, "isProjected": False, "isCachedProjected": False,
                          "isCoincident": False, "specialType": 2})
    require(graph.Resolve(point.Fields["rParent"]) == sketch, "Selected point has another sketch owner")
    coordinates = PointCoords(point.Fields["point"])
    cache = only(LinkedNodes(graph, reference, "caches"), "point cache")
    require(cache.ClassName == "ETCachedPoint3d", "Point reference has an unsupported cache")
    CheckIdentity(cache.Fields["sketchTransf"])
    cached_owner = ResolveField(graph, cache, "progenitor", "EntityProgenitor")
    cached_recipe = ResolveField(graph, cached_owner, "m_entityRecipe", "SketchEntityRecipe")
    require(cached_recipe.Fields == recipe.Fields, "Point cache provenance selects another operand")
    require(close(coordinates, PointCoords(provider.Fields["point3d"]))
            and close(coordinates, PointCoords(cache.Fields["rCachedGeometry"])),
            "Selected sketch point disagrees with saved point or cache")
    return {"provider": provider.ObjectId, "reference": reference.ObjectId,
            "recipe": recipe.ObjectId, "point": point.ObjectId, "tag": point_tag(point),
            "coordinates_cm": coordinates, "prefix_hex": prefix, "boundingbox_index": index}


def prove_axis(graph, component, asset, features, provider_records):
    support_feature, feature, _, revolve = features
    sketch = ResolveField(graph, support_feature, "rSketch", "MSketch")
    require(graph.Resolve(sketch.Fields["rDcNode"]) == support_feature,
            "Support sketch and feature owner are not reciprocal")
    CheckIdentity(sketch.Fields["occurrenceTransform"])
    CheckIdentity(ResolveField(graph, sketch, "UCS", "CoordinateSystem").Fields["transform"])
    CheckIdentity(ResolveField(graph, support_feature, "rSketchPlaneMatrix", "DRMatrix").Fields["matrix3d"])
    axis = ResolveField(graph, feature, "rWorkAxis", "WorkAxis")
    vector = ResolveField(graph, feature, "rWorkAxisRef", "DRVector")
    collection = ResolveField(graph, component, "rWorkGeometries", "WorkGeometries")
    RequireFields(feature, {"creationType": 3})
    RequireFields(vector, {"axisTrackType": 8})
    RequireFields(axis, {"isOrigin": False, "originName": ""})
    require(graph.Resolve(axis.Fields["rDcNode"]) == feature
            and graph.Resolve(axis.Fields["rParent"]) == collection
            and graph.Resolve(collection.Fields["rParent"]) == component
            and LinkedNodes(graph, collection, "children") == (axis,)
            and LinkedNodes(graph, collection, "groupChildren") == (axis,),
            "Construction axis is not owned by the selected component")
    check_owner(graph, vector, feature)
    providers = LinkedNodes(graph, vector, "dataRefs")
    require(len(providers) == 2 and len({node.ObjectId for node in providers}) == 2
            and {node.ObjectId for node in providers} == set(provider_records)
            and set(providers) == set(graph.ByClass("DRPoint")),
            "Axis vector does not retain exactly two distinct point providers")
    points = [selected_point(graph, provider, feature, sketch, component, asset,
                             provider_records[provider.ObjectId])
              for provider in providers]
    first, second = [point["coordinates_cm"] for point in points]
    difference = tuple(b - a for a, b in zip(first, second, strict=True))
    require(points[0]["point"] != points[1]["point"] and hypot(*difference) > 0,
            "TwoPoint axis uses duplicate sketch points")
    require(vector.Fields["line3d"] == axis.Fields["line"], "Axis and vector line copies disagree")
    line = ObjectFields(axis.Fields["line"])
    require(close(PointCoords(line["pointOnLine"]), first)
            and close(PointCoords(line["parametricDirection"]), difference),
            "Saved directed axis disagrees with its ordered point operands")
    data = ResolveField(graph, revolve, "rAxisDataRef", "ModelDataRef")
    check_owner(graph, data, revolve)
    reference = only(LinkedNodes(graph, data, "dataRefs"), "revolve axis selection")
    require(reference.ClassName == "EntityDataRef", "Revolve axis selection has wrong class")
    check_owner(graph, reference, revolve)
    check_scope(reference, asset, component)
    recipe = ResolveField(graph, reference, "rRecipe", "EntityRecipe")
    require(graph.ResolveId(recipe.Fields["m_entityId"]) == axis,
            "Revolve selection does not use this construction axis")
    return {"work_axis": axis.ObjectId, "feature": feature.ObjectId,
            "support_sketch": sketch.ObjectId, "ordered_points": points,
            "origin_cm": first, "direction": tuple(i / hypot(*difference) for i in difference)}


def prove_angles(graph, revolve):
    RequireFields(revolve, {"booleanOperation": 4, "isFullRevolve": False,
                            "isProjectAxis": False, "isSolidOperation": True,
                            "isSymmetric": False, "isTwoSide": True,
                            "rFromEntityRef": None, "rToEntityRef": None})
    result = []
    identifiers = set()
    for field, role in (("rAlongAngle", "AlongAngle"), ("rAgainstAngle", "AgainstAngle")):
        binding = ResolveField(graph, revolve, field, "DcDoubleParameter")
        check_owner(graph, binding, revolve, geometry_update=False)
        parameter = ResolveField(graph, binding, "parameter", "Parameter")
        RequireFields(parameter, {"name": role, "unit": "deg", "isDriven": False})
        require(graph.Resolve(binding.Fields["rrOwnerFeature"]) == revolve
                and graph.Resolve(parameter.Fields["dcParameter"]) == binding
                and NumberValue(binding.Fields["value"]) == NumberValue(parameter.Fields["value"])
                and parameter.ObjectId not in identifiers,
                "Revolve angle has another binding, owner, or value")
        identifiers.add(parameter.ObjectId)
        result.append((role, parameter.ObjectId, NumberValue(parameter.Fields["value"])))
    require(0 < result[0][2] and 0 < result[1][2]
            and result[0][2] != result[1][2], "Revolve does not have positive unequal angles")
    return result


def topology(state, index):
    root = state.Entities[index]
    require(isinstance(root, BodyNode), "Geometry closure does not start from a BODY")
    faces = BodyFaces(state, root)
    closure = set(BodyClosure(state, index))
    counts = Counter(type(state.Entities[value]).__name__ for value in closure)
    return faces, closure, counts


def prove_snapshot(model, graph, component, profile, revolve, live, active, snapshot):
    cache_bodies = ResolveField(graph, component, "rCacheBodies", "Bodies")
    require(graph.Resolve(cache_bodies.Fields["rParent"]) == component
            and not LinkedNodes(graph, cache_bodies, "children") and not LinkedNodes(graph, cache_bodies, "groupChildren"),
            "Snapshot body collection names another component or explicit body")
    serializer = ResolveField(graph, cache_bodies, "rBRepSerializer", "BRepSerializer")
    require(graph.Resolve(serializer.Fields["rBodies"]) == cache_bodies
            and serializer.Fields["rBody"] is None
            and not MappingItems(serializer.Fields["mapBodyId"])
            and model.Snapshots[0].Name == "Breps.BlobParts/" + serializer.Fields["partName"],
            "Snapshot member does not match the selected cache serializer")
    generator = ResolveField(graph, serializer, "topEntityPIDGenerator", "PassiveIdGenerator")
    RequireFields(generator, {"rBodies": None, "rBody": None})
    tool = ResolveField(graph, revolve, "rRevolveToolBody", "DcRevolveToolBody")
    require(graph.Resolve(tool.Fields["rRevolveFeature"]) == revolve
            and graph.Resolve(tool.Fields["rParentFeature"]) == revolve,
            "Passive solid does not originate from the selected revolve tool")
    profile_ref = only(LinkedNodes(graph, revolve, "profileDataRefs"), "revolve selected profile")
    require(profile_ref.ClassName == "ModelDataRef"
            and graph.Resolve(profile_ref.Fields["rParentFeature"]) == revolve,
            "Profile cache has another feature owner")
    region = only(LinkedNodes(graph, profile_ref, "dataRefs"), "one selected sketch region")
    require(region.ClassName == "SketchRegionRef"
            and graph.Resolve(region.Fields["rParentFeature"]) == revolve,
            "Profile cache has another owning sketch region")
    scope = ObjectFields(region.Fields["rScope"])
    require(scope == {"assetId": model.Asset.AssetId, "scopeIdType": 1,
                      "segmentId": profile.SegmentId, "scopeEntityIdentifier": str(profile.ObjectId)},
            "Profile region scope names another sketch")
    region_recipe = ResolveField(graph, region, "rRecipe", "SketchRegionRecipe")
    require(graph.Resolve(region_recipe.Fields["rSketchRegionRef"]) == region,
            "Selected profile region recipe has another owner")
    identifiers = {
        "solid": ReadCacheId(graph, tool, "toolbodyCaches", model.Asset.AssetId, component),
        "profile": ReadCacheId(graph, region, "caches", model.Asset.AssetId, component),
        "sketch": profile.Fields["bodyId"],
    }
    CheckSnapHead(snapshot, live)
    expected_solid = CanonicalBody(live, active)
    result = []
    reached = set()
    for index, value in enumerate(snapshot.Entities):
        if not isinstance(value, BodyNode):
            continue
        faces, closure, counts = topology(snapshot, index)
        require(not reached & closure, "Snapshot roots share owned entities")
        reached.update(closure)
        if CanonicalBody(snapshot, index) == expected_solid:
            role = "solid"
        elif len(faces) == 1:
            role = "profile" if faces[0].DoubleSided else "sketch"
            require(counts["SketchAttrib"] == 8 and counts["EdgeNode"] == 4,
                    "Passive sketch sheet lacks the complete four-edge inventory")
        else:
            raise ValueError("Saved solid does not match the active journal BODY")
        result.append({"ordinal": index, "role": role, "passive_id": identifiers[role]})
    addresses = SeriesItems(generator.Fields["addressOfTopEntities"])
    require(reached == set(range(1, len(snapshot.Entities)))
            and len(result) == len({row["role"] for row in result}) == 3
            and len(set(identifiers.values())) == 3
            and min(identifiers.values()) > 0
            and tuple(row["passive_id"] for row in result) == SeriesItems(generator.Fields["scanOrderIndex"])
            and len(addresses) == len(set(addresses)) == 3 and min(addresses) > 0
            and generator.Fields["nextId"] > max(identifiers.values()),
            "Passive BODY coverage or scan identities disagree")
    return result


def prove_body(model, graph, component, fragment, features, archive, asset_path):
    _, _, profile_feature, revolve = features
    profile = ResolveField(graph, profile_feature, "rSketch", "MSketch")
    dcbody = only(LinkedNodes(graph, revolve, "dcBodies"), "revolve result body")
    require(dcbody.ClassName == "DcBody" and graph.Resolve(dcbody.Fields["rOwnFeature"]) == revolve
            and LinkedNodes(graph, fragment, "dcBodies") == (dcbody,),
            "Design result body and feature owner are not reciprocal")
    body = ResolveField(graph, dcbody, "rBody", "Body")
    RequireFields(dcbody, {"isEliminated": False})
    RequireFields(body, {"bodyType": 2, "overriddenBody": None, "rOwningDeriveFeature": None})
    collection = ResolveField(graph, component, "rBodies", "Bodies")
    require(graph.Resolve(collection.Fields["rParent"]) == component
            and LinkedNodes(graph, collection, "children") == (body,)
            and LinkedNodes(graph, collection, "groupChildren") == (body,)
            and graph.Resolve(body.Fields["rParent"]) == collection
            and dcbody.Fields["bodyUuid"] == body.Fields["persistentId"],
            "Native result BODY is outside the component or persistent identity")
    serializer = ResolveField(graph, collection, "rBRepSerializer", "BRepHistorySerializer")
    require(graph.Resolve(serializer.Fields["rBodies"]) == collection
            and serializer.Fields["rBody"] is None,
            "History serializer has another BODY owner")
    entry = only(MappingItems(serializer.Fields["mapBodyId"]), "history BODY map row")
    handle = entry.First
    require(type(handle) is int and handle >= 0 and graph.ResolveId(entry.Second) == body,
            "Native history map does not identify the selected BODY")
    history_part = only(model.Bodies, "history member")
    snapshot_part = only(model.Snapshots, "snapshot member")
    require(history_part.PartName == "Breps.BlobParts/" + serializer.Fields["partName"],
            "History BODY map names a different member")
    history, snapshot = history_part.History, snapshot_part.Snapshot
    require(isinstance(history, JournalModel) and isinstance(snapshot, GeometryState),
            "Revolve body and snapshot require complete typed ASM states")
    raw_history = archive.read(asset_path + "/" + history_part.PartName)
    raw_snapshot = archive.read(asset_path + "/" + snapshot_part.Name)
    require(raw_history[:15] == raw_snapshot[:15] == b"ASM BinaryFile4"
            and history.Header.IntWidth == snapshot.Header.IntWidth == 4,
            "Revolve corpus requires witnessed ASM4 framing")
    original_root = ReadAsmBody(ReadAsmTable(raw_history), handle, frozenset((handle,)))
    require(isinstance(history.Entities[original_root], BodyNode)
            and history.Entities[original_root].Prefix.EntityTag == handle,
            "Raw initial BODY disagrees with typed journal identity")
    stream = history.Stream
    require(stream.CurrentStateId == stream.MaxStateId == revolve.Fields["endModelHS"]
            and history.States[stream.InitialNode].StateId == revolve.Fields["startModelHS"]
            and stream.NextEntityTag > handle, "Revolve history state is stale or differently owned")
    live = ReadDualLive(history, stream.CurrentStateId)
    active = only((i for i, value in enumerate(live.Entities) if isinstance(value, BodyNode)), "active journal BODY")
    require(live.Entities[active].Prefix.EntityTag == handle, "Active journal BODY disagrees with native map")
    faces, closure, counts = topology(live, active)
    require(closure == set(range(1, len(live.Entities))) and len(faces) == 6
            and all(not face.DoubleSided and face.Contained is None for face in faces)
            and counts["EdgeNode"] == 12 and counts["VertexNode"] == 8 and counts["CoedgeNode"] == 24,
            "Active journal BODY has incomplete closed topology")
    for index in closure:
        value = live.Entities[index]
        if isinstance(value, CoedgeNode):
            require(0 <= value.Partner < len(live.Entities), "Active solid has an unpaired coedge")
            partner = live.Entities[value.Partner]
            require(isinstance(partner, CoedgeNode) and partner.EdgeRef == value.EdgeRef
                    and partner.Reversed != value.Reversed and partner.Partner == index,
                    "Active solid coedge pairing disagrees")
    passive = prove_snapshot(model, graph, component, profile, revolve, live, active, snapshot)
    cache = ObjectFields(body.Fields["cache"])
    return {"design_body": body.ObjectId, "history_serializer": serializer.ObjectId,
            "handle": handle, "initial_ordinal": original_root, "active_ordinal": active,
            "state": stream.CurrentStateId, "shells": 1, "faces": len(faces),
            "edges": counts["EdgeNode"], "vertices": counts["VertexNode"],
            "passive_roots": passive, "history_sha256": sha256(raw_history).hexdigest(),
            "snapshot_sha256": sha256(raw_snapshot).hexdigest(),
            "history_part": history_part.PartName, "snapshot_part": snapshot_part.Name,
            "volume_cm3": NumberValue(cache["volume"]), "area_cm2": NumberValue(cache["area"]),
            "centroid_cm": PointCoords(cache["cog"])}


def prove_archive(payload):
    model = ReadDocument(payload)
    graph = BuildGraph(model)
    component = graph.OneClass("FusionComponent")
    fragment, features = OrderedFeatures(graph, component)
    require(tuple(feature.ClassName for feature in features) ==
            ("DcSketch", "DcWorkAxis", "DcSketch", "DcRevolveFeature"),
            "Revolve source has another feature sequence")
    with ZipFile(BytesIO(payload)) as archive:
        bulk = only((name for name in archive.namelist()
                     if name.endswith("/FusionDesignSegmentType1/BulkStream.dat")), "active Design bulk member")
        asset_path = bulk.rsplit("/FusionDesignSegmentType1/", 1)[0]
        data = archive.read(bulk)
        records, _ = design_records(data, archive.read(bulk.replace("BulkStream", "MetaStream")))
        providers = {}
        for record in records:
            if record.class_guid == "69EE2FA7-BCC7-449E-9CA9-976CEFDFED44":
                require(record.is_primary and record.object_id not in providers, "Duplicate or nonprimary DRPoint record")
                providers[record.object_id] = data[record.body:record.end]
        result = {
            "axis": prove_axis(graph, component, model.Asset.AssetId, features, providers),
            "angles": prove_angles(graph, features[-1]),
            "body": prove_body(model, graph, component, fragment, features, archive, asset_path),
        }
    return result
