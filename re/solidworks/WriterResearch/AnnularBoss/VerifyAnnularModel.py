"""Drive the actual typed annular radial serializer from a new SDK design."""

from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[3] / "src")]

from AnnularModel import emit_radial_model, prepare_annular_model
from OriginSketch import KObjectList, KSketchClass
from PartArchive import PartArchiveWriter
from VerifyRadialParents import DRAFT
from VerifySketchGeometry import require
from convert.adapters.solidworks.Archive.Construction.Nodes.PersistentIds import PersistentIds
from convert.adapters.solidworks.Container.ArchiveCursor import ArchiveCursor
from convert.adapters.solidworks.Sketch.CircularMembers import CircularCursor, ReadPoints
from interchange.Enums.EnumFeatures import BooleanOp, FeatureKind
from interchange.Enums.EnumGeometry import GeometryKind
from interchange.Enums.EnumValues import ValueKind
from interchange.Features.FeatureBody import DesignBody
from interchange.Features.FeatureExtrude import ExtrudeFeature
from interchange.Features.FeatureStep import FeatureStep
from interchange.Records.RecordConfig import Configuration
from interchange.Records.RecordParameter import Parameter, ParameterValue
from interchange.Records.RecordSource import CadSource
from interchange.document.Models.DocumentModel import CadDocument
from interchange.geometry.Models.GeometryCurves import CircleGeometry, PointGeometry
from interchange.geometry.Models.Sketch import ConstraintRef, Sketch, SketchEntity, SketchRelation
from interchange.geometry.Models.SupportPlane import SupportPlane
from interchange.geometry.Models.Transform import Transform
from interchange.geometry.Models.VectorPlane import PlaneVector


def authored(outer_radius=17.625, depth=14.875):
    center = PlaneVector(2.875, -6.125)
    body = DesignBody("body/output", "FreshAnnularBoss", "feature/boss")
    lengths = [
        Parameter("parameter/outer", "outer_driver", ParameterValue(outer_radius, ValueKind.KLength, "mm"),
                  owner_id="sketch/profile"),
        Parameter("parameter/inner", "inner_driver", ParameterValue(5.375, ValueKind.KLength, "mm"),
                  owner_id="sketch/profile"),
        Parameter("parameter/depth", "boss_depth", ParameterValue(depth, ValueKind.KLength, "mm"),
                  owner_id=body.final_feature_id),
    ]
    entities = (
        SketchEntity("point/centre", GeometryKind.KPoint, PointGeometry(center), construction=True, fixed=True),
        SketchEntity("ring/inner", GeometryKind.KCircle, CircleGeometry(center, 5.375),
                     attributes={"solidworks.center_sketch_entity_id": "point/centre"}),
        SketchEntity("ring/outer", GeometryKind.KCircle, CircleGeometry(center, outer_radius),
                     attributes={"solidworks.center_sketch_entity_id": "point/centre"}),
    )
    constraints = (
        SketchRelation("constraint/fix", "fixed", (ConstraintRef(entities[0].id),)),
        SketchRelation("constraint/inner", "radius", (ConstraintRef(entities[1].id),), lengths[1].id),
        SketchRelation("constraint/outer", "radius", (ConstraintRef(entities[2].id),), lengths[0].id),
    )
    sketch = Sketch("sketch/profile", "NewAnnularProfile", "plane/front", entities, constraints,
                    (lengths[0].id, lengths[1].id), ((entities[1].id,), (entities[2].id,)))
    boss = FeatureStep(body.final_feature_id, body.name, FeatureKind.KExtrusion, 0,
                       sketch_id=sketch.id, parameter_ids=(lengths[2].id,), operation=BooleanOp.KCreate,
                       definition=ExtrudeFeature(lengths[2].value))
    return CadDocument(
        CadSource("kit-neutral", "<authored-in-memory>", "0" * 64),
        (Configuration("configuration/default", "Default", True),), tuple(lengths),
        (SupportPlane(sketch.support_plane_id, "Front Plane", Transform()),),
        (sketch,), (), (boss,), (body,),
    )


def emit(document, merge):
    serialized = document.to_json()
    loaded = CadDocument.from_json(serialized)
    model = prepare_annular_model(loaded, merge_request=merge)
    writer = PartArchiveWriter()
    writer.begin_object(KObjectList, 1)
    writer.begin_object(KSketchClass, 1)
    sketch_index = writer.next_index - 1
    original = writer.Snapshot()
    start = len(writer.build())
    drivers = PersistentIds(41)
    annotations = {"ring/inner": ((0.006125, -0.01575, 0.000125), 0),
                   "ring/outer": ((0.024875, 0.004125, 0.0), 0)}
    values, owner = emit_radial_model(writer, model, sketch_index, drivers, annotations, DRAFT)
    raw = writer.build()
    cursor = CircularCursor(ArchiveCursor(raw, start, original.NextIndex, dict(original.Classes), dict(original.Objects)))
    points = ReadPoints(cursor)
    expected = (*model.geometry.center_m,)
    require(points[0]["xy_m"] == expected and not cursor.PointReferences, "generated centre ownership differs")
    native_names = [value.FieldsValue["f28"].FieldsValue["f18"].FieldsValue["f08"] for value in values]
    require(native_names == ["outer_driver", "inner_driver"]
            and [value.FieldsValue["f50"] for value in values] == [41, 42],
            "native editable names or identities did not derive from owned model drivers")
    return model, {"span_sha256": sha256(raw[start:]).hexdigest(), "byte_count": len(raw) - start,
                   "display_list_slot": owner, "object_map_end": writer.next_index,
                   "depth_mm": model.depth_mm, "merge_request": merge,
                   "geometry_ids": list(model.circle_ids), "driver_names": native_names}


def main():
    document = authored()
    original, report = emit(document, False)
    _, edit_radius = emit(authored(19.25), False)
    _, edit_depth = emit(authored(depth=15.625), True)
    require(report["span_sha256"] != edit_radius["span_sha256"], "radius edit did not change emitted radial bytes")
    require(report["span_sha256"] == edit_depth["span_sha256"] and edit_depth["depth_mm"] == 15.625,
            "a later Boss depth edit altered sketch bytes")
    sketch = document.sketches[0]
    foreign_circle = replace(sketch.entities[2], attributes={"solidworks.center_sketch_entity_id": "point/foreign"})
    bad_sketch = replace(sketch, entities=(*sketch.entities[:2], foreign_circle))
    try:
        prepare_annular_model(replace(document, sketches=(bad_sketch,)), merge_request=original.merge_request)
    except ValueError as error:
        require("two ordinary ordered circular boundaries" in str(error), "unexpected foreign centre refusal")
    else:
        raise ValueError("foreign centre with congruent coordinates was accepted")
    print(json.dumps({"fresh": report, "radius_edit": edit_radius, "depth_edit": edit_depth}, sort_keys=True))


if __name__ == "__main__":
    main()
