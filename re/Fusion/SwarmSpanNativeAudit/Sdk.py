from pathlib import Path
import subprocess
import sys

from Custody import digest, require
from Models import near, normalize_expression


def select_runtime(root, revision):
    head = subprocess.check_output(["git", "-C", str(root), "rev-parse", "HEAD"], text=True).strip()
    require(head == revision, "verification SDK checkout is not at the requested revision")
    changes = subprocess.check_output(["git", "-C", str(root), "status", "--porcelain",
                                       "--", "src/convert", "src/interchange"], text=True)
    require(not changes.strip(), "verification SDK sources have local changes")
    sys.path.insert(0, str(root / "src"))
    import convert

    require(Path(convert.__file__).resolve().is_relative_to(root / "src"),
            "verification loaded a different SDK checkout")


def read_sdk(path, expected, mode):
    from convert import open_document
    from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
    from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
    from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument

    document = open_document(path, strict=True)
    require(document.source.sha256 == digest(path), "strict SDK read reports other source bytes")
    require(document.brep is not None and not document.brep_payloads and not document.diagnostics,
            "strict SDK read has no complete typed boundary geometry")
    (body,) = document.bodies
    feature = document.feature_timeline[-1]
    require(feature.definition.SideMode == mode and body.final_feature_id == feature.id,
            "strict SDK feature or result body link differs")
    require([node.name for node in document.feature_timeline] ==
            [node["name"] for node in expected["timeline"]], "strict SDK timeline differs")
    require(len(document.parameters) == len(expected["parameters"]), "strict SDK parameter count differs")
    parameters = {parameter.name: parameter for parameter in document.parameters}
    for wanted in expected["parameters"]:
        actual = parameters[wanted["name"]]
        require(actual.attributes["native_name"] == wanted["role"] and actual.owner_id == feature.id
                and actual.id in feature.parameter_ids, "strict SDK parameter binding differs")
        require(actual.value.unit == ("mm" if wanted["unit"] == "mm" else "rad"),
                "strict SDK parameter unit differs")
        near(actual.value.value, wanted["value"] * (10 if wanted["unit"] == "mm" else 1),
             f"strict SDK parameter {actual.name}")
        require(normalize_expression(actual.expression.source) == normalize_expression(wanted["expression"]),
                f"strict SDK {actual.name} expression differs")
    native = ReadDocument(path.read_bytes())
    context = SelectExtrusion(BuildGraph(native))
    physical = context.BodyNode.Fields["physicalMaterial"]
    visual = context.BodyNode.Fields["visualMaterial"]
    (material,) = (value for value in document.materials if value.id == body.material_id)
    ids = {key: asset_id(value) for key, value in (("material", physical), ("appearance", visual))}
    ids["density"] = material.Density / 1e6
    require(document.support_planes and document.sketches and ids["density"] > 0,
            "strict SDK support, sketch or density is missing")
    check_topology(body.topology, expected["bodies"][0])
    return {"graph": (document.feature_timeline, document.sketches, document.support_planes,
                      document.materials, body.material_id, body.final_feature_id,
                      document.selections, document.configurations),
            "style": (physical, visual), "ids": ids}


def asset_id(fields):
    (identity,) = (entry.Value for group in fields.Groups for entry in group.Fields
                   if entry.FieldName == "proteinMaterialID")
    require(isinstance(identity, str) and identity, "stored visual or physical ID is missing")
    return identity


def check_topology(topology, body):
    require(topology.valid and topology.solid_count == 1 and
            (topology.face_count, topology.edge_count, topology.vertex_count)
            == (body["faces"], body["edges"], body["vertices"]), "strict SDK topology differs")
    near(topology.volume, body["volume_cm3"] * 1000, "strict SDK volume")
    near(topology.surface_area, body["area_cm2"] * 100, "strict SDK area")
    for point, expected in ((topology.bounding_box.minimum, body["min_cm"]),
                            (topology.bounding_box.maximum, body["max_cm"])):
        for actual, wanted in zip((point.x, point.y, point.z), expected, strict=True):
            near(actual, wanted * 10, "strict SDK bounds")
