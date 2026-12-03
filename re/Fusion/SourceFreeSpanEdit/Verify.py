"""Verify the independently generated saved snapshot and guard against malformed archives."""

from dataclasses import replace
from math import isclose, pi

from convert import open_document
from convert.adapters.Fusion.Native.Circular.DualSnapshots.ReadCacheId import ReadCacheId
from convert.adapters.Fusion.Native.Circular.ReadCircle import ReadCircle
from convert.adapters.Fusion.Native.Circular.RotaryMass import RotaryMass
from convert.adapters.Fusion.Native.Circular.Snapshots.SnapFaces import BodyFaces
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.GraphChecks import LinkedNodes
from convert.adapters.Fusion.Native.Graph.GraphValues import PointCoords, ObjectFields, SeriesItems
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.Formats.Fusion.BrepCodec.Journal.Attributes.TagAttrib import TagAttrib
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.BodyNode import BodyNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EdgeNode import EdgeNode
from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from convert.Formats.Fusion.GeometryCodec.Frustum.FrustumBody import FrustumBody


def verify_owners(model, graph, context):
    (snapshot,) = model.Snapshots
    state = snapshot.Snapshot
    roles = {}
    for index, entity in enumerate(state.Entities):
        if not isinstance(entity, BodyNode):
            continue
        faces = BodyFaces(state, entity)
        if len(faces) == 3:
            name = "solid"
        elif len(faces) == 1:
            name = "profile" if faces[0].DoubleSided else "sketch"
        else:
            raise ValueError("Unexpected generated snapshot body type")
        if name in roles:
            raise ValueError("Duplicated generated snapshot role")
        roles[name] = index

    cache = graph.Resolve(context.Component.Fields["rCacheBodies"])
    serializer = graph.Resolve(cache.Fields["rBRepSerializer"])
    generator = graph.Resolve(serializer.Fields["topEntityPIDGenerator"])
    tool = graph.Resolve(context.Extrude.Fields["rExtrudeToolBody"])
    (profile,) = LinkedNodes(graph, context.Extrude, "profileDataRefs")
    (region,) = LinkedNodes(graph, profile, "dataRefs")
    actual = (
        ReadCacheId(graph, tool, "toolbodyCaches", model.Asset.AssetId, context.Component),
        ReadCacheId(graph, region, "caches", model.Asset.AssetId, context.Component),
        context.Sketch.Fields["bodyId"],
    )
    if actual != tuple(roles[name] for name in ("solid", "profile", "sketch")):
        raise ValueError("Resolved snapshot owner does not identify its physical root")
    if (
        graph.Resolve(serializer.Fields["rBodies"]) != cache
        or graph.Resolve(tool.Fields["rExtrudeFeature"]) != context.Extrude
        or snapshot.Name != f"Breps.BlobParts/{serializer.Fields['partName']}"
        or SeriesItems(generator.Fields["scanOrderIndex"]) != actual
        or SeriesItems(generator.Fields["addressOfTopEntities"]) != (0, 0, 0)
        or generator.Fields["nextId"] != max(actual) + 1
        or len(graph.ByClass("ETCachedTopology")) != 2
    ):
        raise ValueError("Saved snapshot serializer and passive allocation disagree")
    return roles


def verify(payload, request):
    model = ReadDocument(payload)
    if ReadDocument(EmitParsed(model)) != model:
        raise ValueError("Typed archive round trip lost generated state")
    graph = BuildGraph(model)
    context = SelectExtrusion(graph)
    snapshot_roots = verify_owners(model, graph, context)
    circle = ReadCircle(graph, context).Geometry
    document = open_document(payload)
    if document.metadata != {"fusion.read_only": True} or type(document).from_json(document.to_json()) != document:
        raise ValueError("Public SDK inspection boundary or neutral JSON round trip changed")
    if document.configurations[0].name != request.title:
        raise ValueError("Generated title differs from explicit neutral input")
    given_circle = (request.x_mm, request.y_mm, request.radius_mm)
    native_circle = (circle.center.x, circle.center.y, circle.radius)
    if any(not isclose(a, b, rel_tol=1e-12, abs_tol=1e-12) for a, b in zip(native_circle, given_circle, strict=True)):
        raise ValueError("Resolved native profile differs from its explicit circle")

    feature = document.feature_timeline[-1]
    definition = feature.definition
    parameters = {param.id: param for param in document.parameters}
    controls = {
        "rAlongDistance": (definition.AlongParameterId, request.along_mm),
        "rAgainstDistance": (definition.AgainstParameterId, request.against_mm),
        "rTaperAngle": (definition.TaperParameterId, 0.0),
        "side2TaperAngle": (definition.SecondTaperId, 0.0),
    }
    if (
        definition.SideMode != "two_sided"
        or definition.StartOffsetId is not None
        or context.Extrude.Fields["profileLocaltionType"] != 0
        or context.Extrude.Fields["booleanOperation"] != 4
        or len({wanted[0] for wanted in controls.values()}) != len(controls)
    ):
        raise ValueError("Generated feature lost its independent ProfilePlane roles")
    for field, (identity, expected) in controls.items():
        param = parameters[identity]
        binding = graph.Resolve(context.Extrude.Fields[field])
        native = graph.Resolve(binding.Fields["parameter"])
        if (
            native.Identity != identity
            or graph.Resolve(native.Fields["dcParameter"]) != binding
            or graph.Resolve(binding.Fields["rrOwnerFeature"]) != context.Extrude
            or param.owner_id != feature.id
            or not isclose(param.value.value, expected, abs_tol=1e-10)
        ):
            raise ValueError("Generated reciprocal distance or taper owner disagrees")

    (body,) = document.bodies
    top = body.topology
    r, x, y = request.radius_mm, request.x_mm, request.y_mm
    lo, hi = -request.against_mm, request.along_mm
    h = hi - lo
    volume = pi * r**2 * h
    area = 2 * pi * r * (r + h)
    bounds = top.bounding_box
    expected = (volume, area, x-r, y-r, lo, x+r, y+r, hi)
    actual = (top.volume, top.surface_area, bounds.minimum.x, bounds.minimum.y,
              bounds.minimum.z, bounds.maximum.x, bounds.maximum.y, bounds.maximum.z)
    if (top.solid_count, top.face_count, top.edge_count, top.vertex_count) != (1, 3, 2, 2):
        raise ValueError("Generated cylinder topology differs from the analytic solid")
    if any(not isclose(a, b, rel_tol=1e-10, abs_tol=1e-10) for a, b in zip(actual, expected, strict=True)):
        raise ValueError("Generated physical stations, bounds, area or volume disagree")
    RotaryMass(context, FrustumBody(r, r, h, (x, y, lo)))
    native_center = PointCoords(ObjectFields(context.BodyNode.Fields["cache"])["cog"])
    center = (x / 10, y / 10, (lo + hi) / 20)
    if any(not isclose(a, b, rel_tol=1e-10, abs_tol=1e-10) for a, b in zip(native_center, center, strict=True)):
        raise ValueError("Generated center of mass differs from the analytic solid")
    if not any(material.id == body.material_id for material in document.materials):
        raise ValueError("Generated body has no effective material relationship")
    return {
        "root_ordinals": snapshot_roots,
        "parameter_ids": {field: value[0] for field, value in controls.items()},
        "volume_mm3": volume,
        "area_mm2": area,
        "center_cm": center,
        "bounds_mm": (expected[2:5], expected[5:]),
        "strict_read_only": True,
    }


def altered_archive(payload, *, altered_journal):
    model = ReadDocument(payload)
    if altered_journal:
        (body,) = model.Bodies
        entities = body.History.Entities
        cap = next(i for i, member in enumerate(entities) if isinstance(member, PlaneNode))
        plane = entities[cap]
        changed = replace(plane, OriginCm=(plane.OriginCm[0] + 1, *plane.OriginCm[1:]))
        body = replace(body, History=replace(body.History, Entities=(*entities[:cap], changed, *entities[cap + 1:])))
        return EmitParsed(replace(model, Bodies=(body,)))
    (snapshot,) = model.Snapshots
    entities = snapshot.Snapshot.Entities
    index = next(
        i for i, member in enumerate(entities)
        if isinstance(member, TagAttrib) and isinstance(entities[member.Links.OwnerRef], EdgeNode)
    )
    tag = entities[index]
    changed = replace(tag, Groups=(replace(tag.Groups[0], PrimaryId="-7"),))
    state = replace(snapshot.Snapshot, Entities=(*entities[:index], changed, *entities[index + 1:]))
    return EmitParsed(replace(model, Snapshots=(replace(snapshot, Snapshot=state),)))
