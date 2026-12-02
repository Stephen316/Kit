"""Use an explicitly authored neutral model as the generative annular input."""

from dataclasses import dataclass
from math import isclose, isfinite

from FixedCentre import FixedCentre
from RadialPresentation import AnnularLabelIntent, write_sketch_through_radial
from RadialValues import RadialDriver
from SketchGeometry import AnnularGeometry
from convert.adapters.solidworks.Config.RootLayout import KConfigGen
from interchange.Enums.EnumFeatures import BooleanOp, FeatureKind
from interchange.Enums.EnumUnits import UnitSystem
from interchange.Enums.EnumValues import ParameterRole, ValueKind
from interchange.Features.FeatureExtrude import ExtrudeEnd, ExtrudeFeature
from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.GeometryCurves import CircleGeometry, PointGeometry
from interchange.geometry.Models.Transform import KTransformIdentity


@dataclass(frozen=True)
class AnnularModel:
    geometry: AnnularGeometry
    drivers: tuple[RadialDriver, RadialDriver]
    circle_ids: tuple[str, str]
    profile_name: str
    boss_name: str
    depth_name: str
    depth_mm: float
    merge_request: bool


def length_mm(value):
    quantity = value.value
    if (value.kind != ValueKind.KLength or value.unit != "mm" or type(quantity) not in (int, float)
            or not isfinite(quantity) or quantity <= 0):
        raise ValueError("the annular model requires a finite positive millimetre length")
    return float(quantity)


def owned_length(parameters, identifier, owner):
    value = parameters[identifier]
    if value.role != ParameterRole.KDriving or value.expression is not None or value.owner_id != owner:
        raise ValueError("the annular model requires an independently driving literal owned by the feature")
    return value.name, length_mm(value.value)


def root_profile(model):
    (profile,) = model.sketches
    (plane,) = model.support_planes
    if (profile.suppressed or profile.support_plane_id != plane.id
            or plane.transform != KTransformIdentity or plane.support_selection_id is not None
            or plane.offset_parameter_id is not None):
        raise ValueError("the generative annular lane requires an ordinary Front-plane sketch")
    (fixed,) = (relation for relation in profile.constraints if relation.kind == "fixed")
    (centre_ref,) = fixed.references
    (centre,) = (entity for entity in profile.entities if entity.id == centre_ref.entity_id)
    if (centre_ref.point or not fixed.driving or fixed.suppressed or fixed.parameter_id is not None
            or not isinstance(centre.geometry, PointGeometry) or not centre.construction or not centre.fixed):
        raise ValueError("the annular model requires one explicit fixed sketch centre")
    point = centre.geometry.point
    circles = sorted((entity for entity in profile.entities if isinstance(entity.geometry, CircleGeometry)),
                     key=lambda entity: entity.geometry.radius, reverse=True)
    outer, inner = circles
    if (len(profile.entities) != 3 or any(
            circle.construction or circle.fixed or circle.geometry.center != point
            or circle.attributes.get("solidworks.center_sketch_entity_id") != centre.id for circle in circles
    )
            or profile.closed_profile_entity_ids != ((inner.id,), (outer.id,))):
        raise ValueError("the model does not own two ordinary ordered circular boundaries of one fixed centre")
    return profile, point, (outer, inner)


def radius_drivers(profile, circles, geometry, parameters):
    if len(profile.constraints) != 3 or len(profile.parameter_ids) != 2:
        raise ValueError("annular sketch must own exactly two radius relations and one fixed centre")
    drivers = []
    identifiers = set()
    for circle, arc in zip(circles, geometry.arcs, strict=True):
        (relation,) = (item for item in profile.constraints
                       if item.kind == "radius" and tuple(ref.entity_id for ref in item.references) == (circle.id,))
        if (not relation.driving or relation.suppressed or relation.parameter_id not in profile.parameter_ids
                or relation.references[0].point):
            raise ValueError("the radius relation must select exactly its own whole circle")
        name, radius = owned_length(parameters, relation.parameter_id, profile.id)
        if not isclose(radius, circle.geometry.radius, rel_tol=0.0, abs_tol=1e-10):
            raise ValueError("a radius driver differs from its owned circle")
        identifiers.add(relation.parameter_id)
        drivers.append(RadialDriver(arc, name))
    if identifiers != set(profile.parameter_ids):
        raise ValueError("the two circles must own separate radius drivers")
    return tuple(drivers)


def blind_boss(model, profile, parameters):
    (boss,) = model.feature_timeline
    (depth_id,) = boss.parameter_ids
    definition = boss.definition
    if (boss.kind != FeatureKind.KExtrusion or boss.operation != BooleanOp.KCreate
            or boss.suppressed or boss.sketch_id != profile.id or boss.input_feature_ids or boss.selection_ids
            or not isinstance(definition, ExtrudeFeature) or definition.end_condition != ExtrudeEnd.KBlind
            or definition.reversed or definition.symmetric or definition.direction not in (None, KTransformIdentity.z_axis)
            or any(item is not None for item in (definition.second_length, definition.second_end_condition,
                                                 definition.offset, definition.second_offset, definition.draft_angle,
                                                 definition.second_draft_angle))
            or definition.up_to_reference or definition.second_up_to_reference):
        raise ValueError("annular generation requires one authored first-body forward blind Boss without selected regions")
    name, depth = owned_length(parameters, depth_id, boss.id)
    if definition.length is None or length_mm(definition.length) != depth:
        raise ValueError("Boss end length differs from its actual editable depth parameter")
    return boss, name, depth


def prepare_annular_model(model, *, merge_request):
    """Admit an independently authored fresh solid, never original-source writer admission."""
    if type(model) is not CadDocument or type(merge_request) is not bool:
        raise TypeError("fresh annular generation needs a public document and explicit Merge request")
    model.assert_valid()
    if (model.source.format_id != "kit-neutral" or model.units != UnitSystem.KMillimeter
            or model.assembly is not None or model.brep is not None or model.brep_payloads
            or model.meshes or model.materials or model.selections or model.diagnostics
            or model.metadata.get("kit.research_read_status") is not None):
        raise ValueError("this generation lane requires an independent fresh neutral design")
    (configuration,) = model.configurations
    if not configuration.active:
        raise ValueError("the fresh annular model requires one active configuration")
    (body,) = model.bodies
    profile, point, circles = root_profile(model)
    parameters = {parameter.id: parameter for parameter in model.parameters}
    geometry = AnnularGeometry((point.x / 1000, point.y / 1000),
                               circles[0].geometry.radius / 1000, circles[1].geometry.radius / 1000)
    drivers = radius_drivers(profile, circles, geometry, parameters)
    boss, depth_name, depth = blind_boss(model, profile, parameters)
    if body.final_feature_id != boss.id or len(parameters) != 3:
        raise ValueError("the fresh design does not own precisely its one Boss and three editable lengths")
    return AnnularModel(geometry, drivers, tuple(circle.id for circle in circles), profile.name,
                        boss.name, depth_name, depth, merge_request)


def emit_radial_model(writer, model, sketch_object, allocator, annotations, draft):
    """Write from the point count through both U1 parents using authored model inputs."""
    if type(model) is not AnnularModel or set(annotations) != set(model.circle_ids):
        raise ValueError("each authored annotation must belong to one actual sketch circle")
    arcs = dict(zip(model.circle_ids, model.geometry.arcs, strict=True))
    intents = tuple(AnnularLabelIntent(arcs[identifier], point, selected)
                    for identifier, (point, selected) in annotations.items())
    return write_sketch_through_radial(writer, KConfigGen, model.geometry, sketch_object,
                                       model.drivers, allocator, FixedCentre(model.geometry.points[0]),
                                       intents, draft)
