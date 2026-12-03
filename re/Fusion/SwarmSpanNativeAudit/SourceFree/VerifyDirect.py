import argparse
import json
from math import pi
import os
from pathlib import Path
import sys

from CheckArchive import check_typed, close, compare, coords
from Verify import ROOT, command, digest, verify_revision


PRODUCER = "ad03a5c3becaaf1730b88c7b0ca90b462da26d3d"
SDK = "9f84f440e464e9cfc74f2fb92cc1f2a026ab3c02"
CONSTRUCTOR = Path("re/Fusion/SourceFreeSpanEdit/DirectOwned.py")
FROZEN_REQUESTS = "8f7b3945cb7067290b5988c3dd9dc2055d9c17d76eb3a33cb70bcd75b4a1239e"


def geometry(request, along, against):
    x, y, radius = (request[key] for key in ("x_mm", "y_mm", "radius_mm"))
    height = along + against
    return {
        "bounds_mm": [[x - radius, y - radius, -against], [x + radius, y + radius, along]],
        "center_mm": [x, y, (along - against) / 2],
        "area_mm2": 2 * pi * radius * (radius + height),
        "volume_mm3": pi * radius * radius * height,
    }


def check_document(document, request):
    from interchange.geometry.Models.GeometryCurves import CircleGeometry

    document.AssertValid()
    assert document.metadata == {"fusion.read_only": True}
    assert document.configurations[0].name == request["title"]
    (support,) = document.support_planes
    (sketch,) = document.sketches
    (reference, feature) = document.feature_timeline
    assert support.name == "XY" and coords(support.transform.z_axis) == (0, 0, 1)
    assert reference.sketch_id == feature.sketch_id == sketch.id
    assert sketch.support_plane_id == support.id and feature.input_feature_ids == (reference.id,)
    (circle,) = (entity.geometry for entity in sketch.entities if isinstance(entity.geometry, CircleGeometry))
    compare((circle.center.x, circle.center.y, circle.radius),
            (request["x_mm"], request["y_mm"], request["radius_mm"]))
    definition = feature.definition
    assert definition.SideMode == "two_sided" and definition.StartOffsetId is None
    assert coords(definition.Direction) == (0, 0, 1)
    along, against = request["along_mm"], request["against_mm"]
    expected = (
        (definition.AlongParameterId, "AlongDistance", "d1", along, "mm", "mm"),
        (definition.TaperParameterId, "TaperAngle", "d2", 0.0, "rad", "deg"),
        (definition.AgainstParameterId, "AgainstDistance", "d3", against, "mm", "mm"),
        (definition.SecondTaperId, "Side2TaperAngle", "d4", 0.0, "rad", "deg"),
    )
    parameters = {parameter.id: parameter for parameter in document.parameters}
    assert len(parameters) == len(document.parameters) == len(set(feature.parameter_ids)) == 4
    assert set(parameters) == set(feature.parameter_ids) == {row[0] for row in expected}
    for identity, role, name, value, unit, expression_unit in expected:
        parameter = parameters[identity]
        assert parameter.owner_id == feature.id and parameter.name == name
        assert parameter.attributes["native_name"] == role and parameter.value.unit == unit
        assert not parameter.expression.parameter_ids
        literal, actual_unit = parameter.expression.source.split()
        assert actual_unit == expression_unit
        close(float(literal), value)
        close(parameter.value.value, value)
    (body,) = document.bodies
    (material,) = document.materials
    assert body.material_id == material.id and body.final_feature_id == feature.id
    assert material.EntityName == "Kit Generic Material" and material.Density == 1000
    assert tuple(material.ColorValue) == (0.8, 0.8, 0.8, 1.0)
    topology = body.topology
    assert topology.valid and document.brep is not None and not document.brep_payloads
    assert (topology.solid_count, topology.face_count, topology.edge_count, topology.vertex_count) == (1, 3, 2, 2)
    shape = geometry(request, along, against)
    compare((topology.volume, topology.surface_area), (shape["volume_mm3"], shape["area_mm2"]))
    compare(coords(topology.bounding_box.minimum), shape["bounds_mm"][0])
    compare(coords(topology.bounding_box.maximum), shape["bounds_mm"][1])
    return shape, {role: name for _, role, name, *_ in expected}


def verify_native_roles(payload, names):
    from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
    from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
    from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument

    graph = BuildGraph(ReadDocument(payload))
    context = SelectExtrusion(graph)
    roles = ("rAlongDistance", "rTaperAngle", "rAgainstDistance", "side2TaperAngle")
    bindings = tuple(graph.Resolve(context.Extrude.Fields[field]) for field in roles)
    parameters = tuple(graph.Resolve(binding.Fields["parameter"]) for binding in bindings)
    assert len(graph.ByClass("Parameter")) == len(graph.ByClass("DcDoubleParameter")) == 4
    assert len({node.Identity for node in bindings}) == len({node.Identity for node in parameters}) == 4
    for ordinal, (binding, parameter) in enumerate(zip(bindings, parameters, strict=True), 1):
        assert binding.Fields["rparamId"] == ordinal and parameter.Fields["isUserDefined"] is False
        assert graph.Resolve(parameter.Fields["dcParameter"]) == binding
        assert graph.Resolve(binding.Fields["rrOwnerFeature"]) == context.Extrude
        assert graph.Resolve(binding.Fields["rParentFeature"]) == context.Extrude
        assert parameter.Fields["userName"] == names[parameter.Fields["name"]]


def native_intake(path, open_document):
    plan = json.loads(path.read_bytes())
    assert plan["Producer"] == PRODUCER and plan["Status"] == "unmeasured"
    assert digest(Path(plan["ReceiptPath"])) == plan["ReceiptSHA256"]
    assert plan["ExpectedUserParameters"] == []
    assert plan["ExpectedMaterialName"] == "Kit Generic Material"
    close(plan["ExpectedDensityKgPerCm3"], 0.001)
    cases = []
    for row in plan["Cases"]:
        candidate, request = (Path(row[key]) for key in ("CandidatePath", "RequestPath"))
        assert digest(candidate) == row["CandidateSHA256"] and digest(request) == row["RequestSHA256"]
        request = json.loads(request.read_bytes())
        base, roles = check_document(open_document(candidate, strict=True), request)
        assert roles == plan["NativeRoleNames"]
        verify_native_roles(candidate.read_bytes(), roles)
        assert [item["Role"] for item in row["Stages"]] == ["Baseline", "AlongDistance", "AgainstDistance"]
        along, against = request["along_mm"], request["against_mm"]
        for item in row["Stages"]:
            edit_along, edit_against = item["AlongMm"], item["AgainstMm"]
            assert (edit_along != along) == (item["Role"] == "AlongDistance")
            assert (edit_against != against) == (item["Role"] == "AgainstDistance")
            shape = geometry(request, edit_along, edit_against)
            compare(item["CentroidCm"], (value / 10 for value in shape["center_mm"]))
            compare(item["MinMm"], shape["bounds_mm"][0])
            compare(item["MaxMm"], shape["bounds_mm"][1])
            close(item["VolumeCm3"], shape["volume_mm3"] / 1000)
            close(item["AreaCm2"], shape["area_mm2"] / 100)
            close(item["ExpectedMassKg"], shape["volume_mm3"] / 1e6)
        cases.append({"case": row["Case"], "candidate_sha256": row["CandidateSHA256"],
                      "request_sha256": row["RequestSHA256"], "analytic_probe_states": 3,
                      "baseline_volume_mm3": base["volume_mm3"]})
    return {"packet_sha256": digest(path), "cases": cases, "native_measurements_present": False,
            "independent_control_hashes_present": False}


def verify_case(item, arguments, env, open_document):
    request = item["request"]
    assert item["name"].isalnum()
    directory = arguments.output / item["name"]
    directory.mkdir()
    request_path = directory / "Request.json"
    candidate = directory / "Candidate.f3d"
    request_path.write_bytes((json.dumps(request, sort_keys=True) + "\n").encode())
    generated = command((ROOT / "RunGuarded.py", arguments.producer / CONSTRUCTOR,
                         request_path, candidate), directory, env)
    assert generated.returncode == 0, generated.stderr
    receipt = json.loads(generated.stdout)
    assert receipt["request_sha256"] == digest(request_path)
    candidate_hash = digest(candidate)
    assert receipt["candidate_sha256"] == candidate_hash
    assert receipt["vendor_loadable"] is receipt["application_usable"] is False
    document = open_document(candidate, strict=True)
    assert document.source.sha256 == candidate_hash
    shape, roles = check_document(document, request)
    verify_native_roles(candidate.read_bytes(), roles)
    roots = check_typed(candidate.read_bytes(), shape)
    output = directory / "Decoding.json"
    decoded = command(("-m", "convert", "decode", candidate, "--output", output), directory, env)
    assert decoded.returncode == 0, decoded.stderr
    neutral = json.loads(output.read_bytes())
    assert neutral["layer"] == "neutral" and neutral["partial"] is False
    assert type(document).from_json(json.dumps(neutral["document"])) == document
    document_path = directory / "Document.json"
    document_bytes = document.to_json().encode()
    document_path.write_bytes(document_bytes)
    assert open_document(document_path, strict=True) == document
    destination = directory / "Protected.f3d"
    sentinel = b"occupied target for independent direct-owned offline verification"
    destination.write_bytes(sentinel)
    refused = command(("-m", "convert", "convert", document_path, destination,
                       "--overwrite", "--json"), directory, env)
    assert refused.returncode == 1 and not refused.stdout
    diagnostic = json.loads(refused.stderr)["message"]
    assert "conversion-ready" in diagnostic
    assert destination.read_bytes() == sentinel and document_path.read_bytes() == document_bytes
    assert digest(candidate) == candidate_hash
    return {"case": item["name"], "held_out": item["held_out"], "request_sha256": digest(request_path),
            "candidate_sha256": candidate_hash, "expected_geometry": shape, "direct_roles": roles,
            "user_parameter_count": 0, "typed_snapshot_roots": roots, "sdk_cli_json_exact": True,
            "native_archive_input_reads": 0, "persisted_native_export_refusal": diagnostic,
            "destination_unchanged": True, "native_acceptance": False}


def run(arguments):
    verify_revision(arguments.producer, PRODUCER, (CONSTRUCTOR.parent.as_posix(),))
    verify_revision(arguments.sdk, SDK, ("src/convert", "src/interchange"))
    requests = ROOT / "Requests.json"
    assert digest(requests) == FROZEN_REQUESTS
    sys.path.insert(0, str(arguments.sdk / "src"))
    import convert

    assert Path(convert.__file__).resolve().is_relative_to(arguments.sdk / "src")
    env = {**os.environ, "PYTHONPATH": str(arguments.sdk / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
    intake = native_intake(arguments.intake, convert.open_document)
    arguments.output.mkdir()
    rows = json.loads(requests.read_bytes())["cases"]
    result = {"producer_revision": PRODUCER, "sdk_revision": SDK, "frozen_requests_sha256": FROZEN_REQUESTS,
              "constructor_sha256": digest(arguments.producer / CONSTRUCTOR), "verification_sha256": digest(Path(__file__)),
              "guard_sha256": digest(ROOT / "RunGuarded.py"), "native_intake": intake,
              "cases": [verify_case(item, arguments, env, convert.open_document) for item in rows],
              "python": sys.version.split()[0], "vendor_loadable": False, "application_usable": False}
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Verify direct-owned circular spans from sealed Fusion requests.")
    for option in ("producer", "sdk", "intake", "output"):
        parser.add_argument("--" + option, type=lambda value: Path(value).resolve(), required=True)
    run(parser.parse_args())
