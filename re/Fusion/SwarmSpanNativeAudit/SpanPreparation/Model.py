"""Build a prospective neutral model without invoking the Fusion preparation route."""


def make_model(request):
    from convert.Geometry.Extrude.Circular.CircularExtrude import BuildCircular
    from interchange.document.Models.DocumentModel import CadDocument
    from interchange.Enums.EnumFeatures import BooleanOp, FeatureKind
    from interchange.Enums.EnumGeometry import GeometryKind
    from interchange.Enums.EnumValues import ValueKind
    from interchange.Features.FeatureBody import DesignBody
    from interchange.Features.FeatureDistExt import DistanceExtrude
    from interchange.Features.FeatureStep import FeatureStep
    from interchange.geometry.Models.GeometryCurves import CircleGeometry, PointGeometry
    from interchange.geometry.Models.Sketch import Sketch, SketchEntity
    from interchange.geometry.Models.SupportPlane import SupportPlane
    from interchange.geometry.Models.Transform import Transform
    from interchange.geometry.Models.VectorPlane import PlaneVector
    from interchange.geometry.Models.VectorSpace import SpaceVector
    from interchange.materials.MaterialRecord import MaterialRecord
    from interchange.Records.RecordConfig import Configuration
    from interchange.Records.RecordParameter import Expression, Parameter, ParameterValue
    from interchange.Records.RecordSource import CadSource
    from interchange.Records.RecordTopology import TopologyCounts

    center = PlaneVector(*request["center_mm"])
    circle = CircleGeometry(center, request["radius_mm"])
    plane = SupportPlane("plane", "XY", Transform())
    sketch = Sketch(
        "profile", request["sketch_name"], plane.id,
        (SketchEntity("origin", GeometryKind.KPoint, PointGeometry(PlaneVector(0, 0)), fixed=True),
         SketchEntity("center", GeometryKind.KPoint, PointGeometry(center)),
         SketchEntity("circle", GeometryKind.KCircle, circle, attributes={"center_point_id": "center"})),
        closed_profile_entity_ids=(("circle",),),
    )
    along_text, against_text = request["along_expression"], request["against_expression"]
    along, against = tuple((float(text.removesuffix(" mm")) * 0.1) * 10 for text in (along_text, against_text))
    controls = (
        ("along", "d1", along, ValueKind.KLength, "mm", along_text),
        ("taper", "d2", 0.0, ValueKind.KAngle, "rad", "0.0 deg"),
        ("against", "d3", against, ValueKind.KLength, "mm", against_text),
        ("second", "d4", 0.0, ValueKind.KAngle, "rad", "0.0 deg"),
    )
    parameters = tuple(Parameter(identity, name, ParameterValue(value, kind, unit),
                                 expression=Expression(expr), owner_id="extrusion")
                       for identity, name, value, kind, unit, expr in controls)
    reference = FeatureStep("reference", sketch.name, FeatureKind.KReference, 0, sketch_id=sketch.id)
    extrusion = FeatureStep(
        "extrusion", request["feature_name"], FeatureKind.KExtrusion, 1,
        (reference.id,), sketch.id, tuple(value.id for value in parameters), BooleanOp.KCreate,
        DistanceExtrude("along", SpaceVector(0, 0, 1), "two_sided", "against",
                        TaperParameterId="taper", SecondTaperId="second"),
        OutputBodyIds=("cylinder",),
    )
    material = request["material"]
    appearance = MaterialRecord("appearance", material["name"], material["density_kg_per_m3"], tuple(material["rgba"]))
    geometry, volume, area, bounds = BuildCircular(
        "cylinder", plane.transform, circle, -against, along, circle.radius, circle.radius,
    )
    topology = TopologyCounts(1, len(geometry.shells), len(geometry.faces), len(geometry.edges),
                              len(geometry.vertices), volume, area, bounds, True)
    body = DesignBody("cylinder", request["body_name"], extrusion.id, topology, appearance.id)
    doc = CadDocument(
        CadSource("interchange.json", "", ""), (Configuration("default", request["title"], True),),
        parameters, (plane,), (sketch,), (), (reference, extrusion), (body,),
        brep=geometry, materials=(appearance,),
    )
    doc.AssertValid()
    return doc
