"""Research-only, model-derived edit of a literal native circular span driver."""

from dataclasses import fields, is_dataclass, replace
from decimal import Decimal
from math import isfinite

from Geometry import rebuild_history, rebuild_snapshot
from Records import cylinder_cache, rebuild_segments
from convert.adapters.Fusion.Bridge.ReadStrict import ReadStrict
from convert.adapters.Fusion.Native.Circular.ReadCircle import ReadCircle
from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
from convert.adapters.Fusion.Native.Graph.IntegerValue import IntegerValue
from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
from convert.adapters.Fusion.Native.Parameters.ReadParameters import CheckBinding
from convert.adapters.base.ReadOptions import ReadOptions
from convert.Formats.Fusion.BrepCodec.Journal.JournalModel import JournalModel
from convert.Formats.Fusion.BrepCodec.Journal.Snapshot.GeometryState import GeometryState
from convert.Formats.Fusion.DocumentCodec.EmitParsed import EmitParsed
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument
from convert.Formats.Fusion.GraphicsCodec.Model.Values.EntityRef import EntityRef
from convert.Geometry.Extrude.Circular.CircularExtrude import BuildCircular
from interchange.Features.DistanceValues import GetDistValues
from interchange.Features.FeatureDistExt import DistanceExtrude
from interchange.geometry.Models.GeometryCurves import CircleGeometry
from interchange.geometry.Models.Transform import KTransformIdentity
from interchange.Records.RecordParameter import Expression


def identity(node):
    return node.SegmentId, node.ObjectId


def scene_refs(value):
    if isinstance(value, EntityRef):
        yield value.SegmentId, value.ObjectId
    elif is_dataclass(value) and not isinstance(value, type):
        for field in fields(value):
            yield from scene_refs(getattr(value, field.name))
    elif isinstance(value, tuple):
        for member in value:
            yield from scene_refs(member)


def check_graphics(graphics, affected):
    if (
        graphics is None or graphics.MeshSlack or graphics.FusionSlack
        or set(scene_refs(graphics)) & affected
        or any(
            row.Reference.ClassName not in {
                "GroupNode", "GeometryNode", "AIndexBuffer", "ParagraphStyle",
                "BlockStyle", "FTextNode", "VertexFormat", "TextStyle",
            }
            for row in graphics.Objects
        )
    ):
        raise ValueError("Scene contains affected or unqualified display geometry")


def edited_document(source, original, step, definition, radius, circle, amount):
    old_values = {param.id: param for param in source.parameters}
    by_id = dict(old_values)
    if type(amount) not in (int, float) or not isfinite(amount) or not amount:
        raise ValueError("Distance edit requires a finite nonzero millimeter value")
    cm = amount / 10
    if cm * 10 != amount or amount * original.value.value <= 0 or amount == original.value.value:
        raise ValueError("Distance edit must change the value and preserve its sign and precision")
    if original.expression is None or original.expression.parameter_ids:
        raise ValueError("Distance edit requires an independently owned literal")
    text = format(Decimal(str(abs(amount))), "f")
    literal = f"-( {text} mm )" if amount < 0 else f"{text} mm"
    by_id[original.id] = replace(
        original,
        value=replace(original.value, value=amount),
        expression=Expression(literal, language="fusion"),
    )
    old = GetDistValues(step, definition, old_values)
    new = GetDistValues(step, definition, by_id)
    body = source.bodies[0]
    geometry, volume, area, bounds = BuildCircular(
        body.id, KTransformIdentity, circle, new.LowerMm, new.UpperMm, radius, radius
    )
    topology = replace(body.topology, volume=volume, surface_area=area, bounding_box=bounds)
    desired = replace(
        source,
        parameters=tuple(by_id[param.id] for param in source.parameters),
        bodies=(replace(body, topology=topology),),
        brep=geometry,
    )
    desired.AssertValid()
    return desired, old, new, cm, literal


def document_roles(source):
    if (
        "fusion.read_only" not in source.metadata
        or len(source.feature_timeline) != 2 or len(source.bodies) != 1
        or len(source.support_planes) != 1 or len(source.sketches) != 1
    ):
        raise ValueError("Expected the strict read-only circular span family")
    step = source.feature_timeline[-1]
    definition = step.definition
    if not isinstance(definition, DistanceExtrude) or definition.StartOffsetId is not None:
        raise ValueError("Offset-start and nondistance features are outside this experiment")
    if (
        definition.Direction != KTransformIdentity.z_axis
        or source.support_planes[0].transform != KTransformIdentity
    ):
        raise ValueError("Only identity XY distance extrusion is supported")
    profiles = source.sketches[0].closed_profile_entity_ids
    circles = [
        entity.geometry for entity in source.sketches[0].entities
        if profiles == ((entity.id,),) and isinstance(entity.geometry, CircleGeometry)
    ]
    if len(circles) != 1:
        raise ValueError("Expected one resolved circular sketch profile")
    return step, definition, circles[0]


def role_identity(definition, role):
    if role == "along":
        return definition.AlongParameterId
    if role == "against" and definition.AgainstParameterId is not None:
        return definition.AgainstParameterId
    raise ValueError("Requested independent distance role is absent")


def prepare(source, role, amount_mm):
    step, definition, circle = document_roles(source)
    expected_id = role_identity(definition, role)
    original = next(param for param in source.parameters if param.id == expected_id)
    prepared = edited_document(
        source, original, step, definition, circle.radius, circle, amount_mm
    )
    old = prepared[1]
    if old.TaperRadians != 0 or old.SecondTaperRadians not in (None, 0):
        raise ValueError("Circular draft generation requires a different geometry rule")
    return prepared


def edit(payload, role, requested):
    source = ReadStrict(payload, ReadOptions())
    _, definition, circle = document_roles(source)
    expected_id = role_identity(definition, role)
    target = next((param for param in requested.parameters if param.id == expected_id), None)
    if target is None:
        raise ValueError("Requested graph lacks its selected distance driver")
    desired, old, new, cm, literal = prepare(source, role, target.value.value)
    if desired != requested:
        raise ValueError("Requested graph contains changes outside the selected distance edit")
    model = ReadDocument(payload)
    if (
        len(model.Bodies) != 1 or len(model.Snapshots) != 1
        or not isinstance(model.Bodies[0].History, JournalModel)
        or not isinstance(model.Snapshots[0].Snapshot, GeometryState)
    ):
        raise ValueError("Expected the strict read-only circular journal and snapshot")
    graph = BuildGraph(model)
    context = SelectExtrusion(graph)
    binding = (
        context.Along if role == "along"
        else graph.Resolve(context.Extrude.Fields["rAgainstDistance"])
    )
    node = CheckBinding(graph, binding, context)
    if node.Identity != expected_id or ReadCircle(graph, context).Geometry != circle:
        raise ValueError("Native binding or sketch disagrees with the verified neutral graph")
    old_stations = old.LowerMm / 10, old.UpperMm / 10
    new_stations = new.LowerMm / 10, new.UpperMm / 10
    source_body = model.Bodies[0]
    source_snapshot = model.Snapshots[0]
    history = rebuild_history(
        source_body.History, IntegerValue(context.Extrude.Fields["endModelHS"]), old_stations, new_stations
    )
    snapshot = rebuild_snapshot(source_snapshot.Snapshot, old_stations, new_stations)
    check_graphics(
        model.Graphics,
        {identity(value) for value in (context.Extrude, context.BodyNode, context.DcBody, node, binding)},
    )
    cache = cylinder_cache(
        context.BodyNode.Fields["cache"], (circle.center.x, circle.center.y),
        circle.radius, new.LowerMm, new.UpperMm,
    )
    segments = rebuild_segments(
        model.Segments,
        {
            identity(node): {"value": cm, "expression": literal},
            identity(binding): {"value": cm},
            identity(context.BodyNode): {"cache": cache},
        },
    )
    edited = replace(
        model, Segments=segments, Bodies=(replace(source_body, History=history),),
        Snapshots=(replace(source_snapshot, Snapshot=snapshot),), Previews=(),
    )
    candidate = EmitParsed(edited)
    if ReadDocument(candidate) != edited:
        raise ValueError("Generated F3D does not preserve the edited typed state")
    decoded = ReadStrict(candidate, ReadOptions())
    if replace(decoded, source=source.source) != desired:
        raise ValueError("Generated F3D contradicts the requested complete neutral graph")
    return candidate, decoded
