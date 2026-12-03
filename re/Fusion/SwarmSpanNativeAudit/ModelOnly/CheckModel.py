from math import isclose, isfinite
import struct


def ordered_bits(value):
    if value == 0:
        value = 0.0
    bits = struct.unpack(">Q", struct.pack(">d", value))[0]
    return (~bits & 0xFFFFFFFFFFFFFFFF) if bits >> 63 else bits | 0x8000000000000000


def close(actual, expected, label, metrics):
    if not isfinite(actual) or not isfinite(expected):
        raise ValueError(f"{label}: nonfinite physical quantity")
    metrics[label] = {"expected": expected, "actual": actual, "ulp_delta": abs(ordered_bits(expected) - ordered_bits(actual))}
    if not isclose(actual, expected, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError(f"{label}: expected {expected:.17g}, observed {actual:.17g}")


def coords(point):
    return point.x, point.y, point.z


def check_document(document, request, shape, metrics):
    from interchange.geometry.Models.GeometryCurves import CircleGeometry

    document.AssertValid()
    assert document.metadata == {"fusion.read_only": True}
    assert document.configurations[0].name == request["title"]
    (support,) = document.support_planes
    (sketch,) = document.sketches
    sketch_step, feature = document.feature_timeline
    assert support.name == "XY" and coords(support.transform.z_axis) == (0, 0, 1)
    assert sketch_step.sketch_id == feature.sketch_id == sketch.id
    assert sketch.support_plane_id == support.id and feature.input_feature_ids == (sketch_step.id,)
    (circle,) = (entity.geometry for entity in sketch.entities if isinstance(entity.geometry, CircleGeometry))
    for label, actual, wanted in (("sketch_x", circle.center.x, request["x_mm"]),
                                  ("sketch_y", circle.center.y, request["y_mm"]),
                                  ("sketch_radius", circle.radius, request["radius_mm"])):
        close(actual, wanted, label, metrics)
    definition = feature.definition
    reverse = request["mode"] == "reverse"
    assert definition.SideMode == ("one_sided" if reverse else request["mode"])
    assert definition.SecondTaperId == (None if reverse else definition.TaperParameterId)
    assert definition.AgainstParameterId is definition.StartOffsetId is None
    assert coords(definition.Direction) == (0, 0, 1)
    parameters = {parameter.id: parameter for parameter in document.parameters}
    assert len(parameters) == len(document.parameters) == len(feature.parameter_ids) == 2
    assert set(parameters) == set(feature.parameter_ids) == {definition.AlongParameterId, definition.TaperParameterId}
    for identity, name, role, value, unit in (
        (definition.AlongParameterId, "d1", "AlongDistance", request["distance_mm"] * (-1 if reverse else 1), "mm"),
        (definition.TaperParameterId, "d2", "TaperAngle", 0.0, "rad"),
    ):
        parameter = parameters[identity]
        assert parameter.name == name and parameter.owner_id == feature.id
        assert parameter.attributes["native_name"] == role and parameter.value.unit == unit
        assert not parameter.expression.parameter_ids
        close(parameter.value.value, value, role, metrics)
    (body,) = document.bodies
    (material,) = document.materials
    assert body.material_id == material.id and body.final_feature_id == feature.id
    assert material.EntityName == "Kit Generic Material" and material.Density == 1000
    assert tuple(material.ColorValue) == (0.8, 0.8, 0.8, 1.0)
    topology = body.topology
    assert topology.valid and document.brep is not None and not document.brep_payloads
    assert (topology.solid_count, topology.face_count, topology.edge_count, topology.vertex_count) == (1, 3, 2, 2)
    for label, actual, wanted in (("volume_mm3", topology.volume, shape["volume_mm3"]),
                                  ("area_mm2", topology.surface_area, shape["area_mm2"])):
        close(actual, wanted, label, metrics)
    bounds = topology.bounding_box
    for index, (seen, measured) in enumerate(zip((bounds.minimum, bounds.maximum), shape["bounds_mm"], strict=True)):
        for axis, (actual, wanted) in enumerate(zip(coords(seen), measured, strict=True)):
            close(actual, wanted, f"bounds_{index}_{axis}", metrics)
    return parameters[definition.AlongParameterId]


def check_typed(payload, request, shape, metrics):
    from convert.adapters.Fusion.Native.Circular.Snapshots.SnapFaces import BodyFaces
    from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
    from convert.adapters.Fusion.Native.Graph.GraphChecks import LinkedNodes
    from convert.adapters.Fusion.Native.Graph.GraphValues import MappingItems, ObjectFields, PointCoords, SeriesItems
    from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
    from convert.Formats.Fusion.BrepCodec.Journal.Geometry.BodyNode import BodyNode
    from convert.Formats.Fusion.BrepCodec.Journal.JournalModel import JournalModel
    from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import GeometryState
    from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
    from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument

    model = ReadDocument(payload)
    assert ReadDocument(EmitParsed(model)) == model
    (body,) = model.Bodies
    (snapshot,) = model.Snapshots
    assert isinstance(body.History, JournalModel) and isinstance(snapshot.Snapshot, GeometryState)
    state = snapshot.Snapshot
    graph = BuildGraph(model)
    context = SelectExtrusion(graph)
    assert context.Extrude.Fields["profileLocaltionType"] == 0
    assert context.Extrude.Fields["profileOffset"] is None
    counts = {name: len(graph.ByClass(name)) for name in ("Parameter", "DcDoubleParameter")}
    assert counts == {"Parameter": 2, "DcDoubleParameter": 2}
    names = []
    for index, (field, name, role) in enumerate((("rAlongDistance", "d1", "AlongDistance"),
                                                ("rTaperAngle", "d2", "TaperAngle")), 1):
        binding = graph.Resolve(context.Extrude.Fields[field])
        param = graph.Resolve(binding.Fields["parameter"])
        assert param.Fields["userName"] == name and param.Fields["name"] == role
        assert param.Fields["isUserDefined"] is False
        assert binding.Fields["rparamId"] == index
        assert graph.Resolve(param.Fields["dcParameter"]) == binding
        assert graph.Resolve(binding.Fields["rrOwnerFeature"]) == context.Extrude
        assert graph.Resolve(binding.Fields["rParentFeature"]) == context.Extrude
        names.append((name, param))
    table = graph.Resolve(context.Component.Fields["rParameterTable"])
    lookup = graph.Resolve(table.Fields["rParameterSearchByNameHelper"])
    assert tuple((row.First, graph.Resolve(row.Second)) for row in MappingItems(lookup.Fields["parameterMap"])) == tuple(names)
    assert context.Fragment.Fields["nextParamId"] == table.Fields["highWaterMark"] == 2
    center = PointCoords(ObjectFields(context.BodyNode.Fields["cache"])["cog"])
    for index, (actual, wanted) in enumerate(zip(center, shape["center_mm"], strict=True)):
        close(actual * 10, wanted, f"cache_center_{index}", metrics)
    roots = {}
    for index, entity in enumerate(state.Entities):
        if isinstance(entity, BodyNode):
            faces = BodyFaces(state, entity)
            assert len(faces) in (1, 3)
            role = "solid" if len(faces) == 3 else ("profile" if faces[0].DoubleSided else "sketch")
            assert role not in roots
            roots[role] = index
    assert set(roots) == {"solid", "profile", "sketch"}
    cache = graph.Resolve(context.Component.Fields["rCacheBodies"])
    serializer = graph.Resolve(cache.Fields["rBRepSerializer"])
    allocator = graph.Resolve(serializer.Fields["topEntityPIDGenerator"])
    tool = graph.Resolve(context.Extrude.Fields["rExtrudeToolBody"])
    (profile,) = LinkedNodes(graph, context.Extrude, "profileDataRefs")
    (region,) = LinkedNodes(graph, profile, "dataRefs")
    (solid_cache,) = LinkedNodes(graph, tool, "toolbodyCaches")
    (sheet_cache,) = LinkedNodes(graph, region, "caches")
    ordered = tuple(roots[key] for key in ("solid", "profile", "sketch"))
    assert (solid_cache.Fields["cachedEntityId"], sheet_cache.Fields["cachedEntityId"], context.Sketch.Fields["bodyId"]) == ordered
    assert SeriesItems(allocator.Fields["scanOrderIndex"]) == ordered
    style = {}
    for key, label in (("physicalMaterial", "physical_id"), ("visualMaterial", "appearance_id")):
        asset = context.BodyNode.Fields[key]
        (style[label],) = (entry.Value for group in asset.Groups for entry in group.Fields
                           if entry.FieldName == "proteinMaterialID")
    return roots, style
