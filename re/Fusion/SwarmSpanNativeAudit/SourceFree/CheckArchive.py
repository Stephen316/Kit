from math import isclose, pi


def close(actual, expected):
    assert isclose(actual, expected, rel_tol=1e-10, abs_tol=1e-9), (actual, expected)


def compare(values, expected):
    for actual, wanted in zip(values, expected, strict=True):
        close(actual, wanted)


def coords(point):
    return point.x, point.y, point.z


def check_public(document, request):
    from interchange.geometry.Models.GeometryCurves import CircleGeometry

    x, y, radius = (request[key] for key in ("x_mm", "y_mm", "radius_mm"))
    along, against = request["along_mm"], request["against_mm"]
    assert document.metadata == {"fusion.read_only": True}
    assert document.configurations[0].name == request["title"]
    (support,) = document.support_planes
    (sketch,) = document.sketches
    (reference, feature) = document.feature_timeline
    assert support.name == "XY" and coords(support.transform.z_axis) == (0, 0, 1)
    assert sketch.support_plane_id == support.id and feature.sketch_id == sketch.id
    assert feature.input_feature_ids == (reference.id,)
    (circle,) = (entity.geometry for entity in sketch.entities if isinstance(entity.geometry, CircleGeometry))
    compare((circle.center.x, circle.center.y, circle.radius), (x, y, radius))
    definition = feature.definition
    assert definition.SideMode == "two_sided" and definition.StartOffsetId is None
    assert coords(definition.Direction) == (0, 0, 1)
    roles = {
        definition.AlongParameterId: ("AlongDistance", along, "mm"),
        definition.AgainstParameterId: ("AgainstDistance", against, "mm"),
        definition.TaperParameterId: ("TaperAngle", 0.0, "rad"),
        definition.SecondTaperId: ("Side2TaperAngle", 0.0, "rad"),
    }
    assert len(roles) == 4 and set(roles) == set(feature.parameter_ids)
    (user_parameter,) = (parameter for parameter in document.parameters if parameter.id not in roles)
    assert (user_parameter.name, user_parameter.owner_id, user_parameter.value.unit) == ("length", "", "mm")
    assert user_parameter.attributes["native_name"] == "User Parameter"
    assert user_parameter.expression is not None and not user_parameter.expression.parameter_ids
    close(user_parameter.value.value, along)
    for parameter in (value for value in document.parameters if value.id in roles):
        role, value, unit = roles[parameter.id]
        assert parameter.attributes["native_name"] == role and parameter.value.unit == unit
        assert parameter.owner_id == feature.id and parameter.expression is not None
        close(parameter.value.value, value)
    (body,) = document.bodies
    (material,) = document.materials
    assert body.material_id == material.id and body.final_feature_id == feature.id
    topology = body.topology
    assert (topology.solid_count, topology.face_count, topology.edge_count, topology.vertex_count) == (1, 3, 2, 2)
    assert topology.valid and document.brep is not None and not document.brep_payloads
    height = along + against
    volume = pi * radius * radius * height
    area = 2 * pi * radius * (radius + height)
    compare((topology.volume, topology.surface_area), (volume, area))
    lower = (x - radius, y - radius, -against)
    upper = (x + radius, y + radius, along)
    compare(coords(topology.bounding_box.minimum), lower)
    compare(coords(topology.bounding_box.maximum), upper)
    document.AssertValid()
    return {"bounds_mm": [lower, upper], "volume_mm3": volume, "area_mm2": area,
            "center_mm": [x, y, (along - against) / 2], "distance_roles": list(roles.values())}


def check_typed(payload, expected):
    from convert.adapters.Fusion.Native.Circular.Snapshots.SnapFaces import BodyFaces
    from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
    from convert.adapters.Fusion.Native.Graph.GraphChecks import LinkedNodes
    from convert.adapters.Fusion.Native.Graph.GraphValues import ObjectFields, PointCoords, SeriesItems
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
    graph = BuildGraph(model)
    context = SelectExtrusion(graph)
    assert context.Extrude.Fields["profileLocaltionType"] == 0
    assert context.Extrude.Fields["booleanOperation"] == 4
    assert context.Extrude.Fields["profileOffset"] is None
    center = PointCoords(ObjectFields(context.BodyNode.Fields["cache"])["cog"])
    compare(center, (value / 10 for value in expected["center_mm"]))
    roles = {}
    for index, value in enumerate(snapshot.Snapshot.Entities):
        if isinstance(value, BodyNode):
            faces = BodyFaces(snapshot.Snapshot, value)
            if len(faces) == 3:
                role = "solid"
            else:
                assert len(faces) == 1
                role = "profile" if faces[0].DoubleSided else "sketch"
            assert role not in roles
            roles[role] = index
    assert set(roles) == {"solid", "profile", "sketch"}
    for field in ("rAlongDistance", "rAgainstDistance", "rTaperAngle", "side2TaperAngle"):
        driver = graph.Resolve(context.Extrude.Fields[field])
        param = graph.Resolve(driver.Fields["parameter"])
        assert graph.Resolve(param.Fields["dcParameter"]) == driver
        assert graph.Resolve(driver.Fields["rrOwnerFeature"]) == context.Extrude
    cache = graph.Resolve(context.Component.Fields["rCacheBodies"])
    serializer = graph.Resolve(cache.Fields["rBRepSerializer"])
    generator = graph.Resolve(serializer.Fields["topEntityPIDGenerator"])
    tool = graph.Resolve(context.Extrude.Fields["rExtrudeToolBody"])
    (profile,) = LinkedNodes(graph, context.Extrude, "profileDataRefs")
    (region,) = LinkedNodes(graph, profile, "dataRefs")
    (solid_cache,) = LinkedNodes(graph, tool, "toolbodyCaches")
    (sheet_cache,) = LinkedNodes(graph, region, "caches")
    assert (solid_cache.Fields["cachedEntityId"], sheet_cache.Fields["cachedEntityId"],
            context.Sketch.Fields["bodyId"]) == tuple(roles[key] for key in ("solid", "profile", "sketch"))
    assert SeriesItems(generator.Fields["scanOrderIndex"]) == tuple(roles[key] for key in ("solid", "profile", "sketch"))
    return roles
