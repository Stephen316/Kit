import argparse
import json
import os
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parent
PLAN_SHA = "c6fa2a9a414c6ea11dbe7a7bff48a2fd91e010d026ad63c394934ebf709dff48"
SHARED = ROOT.parents[1] / "SourceFree"
sys.path.insert(0, str(SHARED))
from CheckArchive import check_typed
from Verify import command, digest, verify_revision
from VerifyDirect import check_document, verify_native_roles


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False, sort_keys=True) + "\n").encode()


def invoke(arguments, name, request, environment):
    work = arguments.output / name
    work.mkdir()
    request_path = work / "Request.json"
    request_path.write_bytes(json_bytes(request))
    candidate = work / "Candidate.f3d"
    process = command((SHARED / "RunGuarded.py", arguments.producer, request_path, candidate), work, environment)
    return work, request_path, candidate, process


def cap_coordinates(entities, expected):
    from convert.Formats.Fusion.BrepCodec.Journal.Geometry.EllipseNode import EllipseNode
    from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PlaneNode import PlaneNode
    from convert.Formats.Fusion.BrepCodec.Journal.Geometry.PointNode import PointNode

    coordinates = {}
    for kind, field in ((PlaneNode, "OriginCm"), (EllipseNode, "OriginCm"), (PointNode, "PositionCm")):
        values = sorted(getattr(item, field)[2].hex() for item in entities if isinstance(item, kind))
        assert values == sorted(expected), (kind.__name__, values, expected)
        coordinates[kind.__name__] = values
    return coordinates


def exact_archive(payload, document, row, roots):
    from convert.adapters.Fusion.Native.Circular.DualSnapshots.BodyClosure import BodyClosure
    from convert.adapters.Fusion.Native.Graph.BuildGraph import BuildGraph
    from convert.adapters.Fusion.Native.Graph.SelectExtrusion import SelectExtrusion
    from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument

    model = ReadDocument(payload)
    graph = BuildGraph(model)
    context = SelectExtrusion(graph)
    neutral = {item.name: item for item in document.parameters}
    checks = {}
    for field, role, name in (("rAlongDistance", "along", "d1"), ("rAgainstDistance", "against", "d3")):
        wire = graph.Resolve(context.Extrude.Fields[field])
        param = graph.Resolve(wire.Fields["parameter"])
        expected_cm = row[role + "_cm_binary64"]
        expected_mm = row[role + "_projected_mm_binary64"]
        expected_expression = row["request"][role + "_expression"]
        assert wire.Fields["value"].hex() == param.Fields["value"].hex() == expected_cm
        assert neutral[name].value.value.hex() == expected_mm
        assert param.Fields["expression"] == neutral[name].expression.source == expected_expression
        assert not neutral[name].expression.parameter_ids
        value = float(expected_expression.removesuffix(" mm"))
        assert (value * 0.1).hex() == expected_cm and (value / 10).hex() != expected_cm
        checks[role] = {"expression": expected_expression, "driver_cm": expected_cm, "projected_mm": expected_mm,
                        "divide_cm_counterfactual": (value / 10).hex()}
    station_cm = ["-" + row["against_cm_binary64"], row["along_cm_binary64"]]
    journal = model.Bodies[0].History
    saved = model.Snapshots[0].Snapshot
    selected = tuple(saved.Entities[index] for index in BodyClosure(saved, roots["solid"]))
    bounds = document.bodies[0].topology.bounding_box
    stations_mm = [bounds.minimum.z.hex(), bounds.maximum.z.hex()]
    assert stations_mm == ["-" + row["against_projected_mm_binary64"], row["along_projected_mm_binary64"]]
    return {"drivers": checks, "live_cap_cm": cap_coordinates(journal.Entities, station_cm),
            "saved_cap_cm": cap_coordinates(selected, station_cm), "projected_stations_mm": stations_mm}


def admitted(arguments, row, environment, open_document):
    request = row["request"]
    work, request_path, candidate, process = invoke(arguments, row["case"], request, environment)
    assert process.returncode == 0, process.stderr
    observed = json.loads(process.stdout)
    payload = candidate.read_bytes()
    assert observed["request_sha256"] == digest(request_path) and observed["candidate_sha256"] == digest(candidate)
    assert observed["vendor_loadable"] is observed["application_usable"] is False
    doc = open_document(candidate, strict=True)
    projected = {**request, **{role + "_mm": float.fromhex(row[role + "_projected_mm_binary64"])
                              for role in ("along", "against")}}
    shape, roles = check_document(doc, projected)
    verify_native_roles(payload, roles)
    roots = check_typed(payload, shape)
    exact = exact_archive(payload, doc, row, roots)
    cli_json = work / "Decoded.json"
    cli = command(("-m", "convert", "decode", candidate, "--output", cli_json), work, environment)
    assert cli.returncode == 0, cli.stderr
    report = json.loads(cli_json.read_bytes())
    assert report["layer"] == "neutral" and report["partial"] is False
    assert type(doc).from_json(json.dumps(report["document"])) == doc
    neutral = work / "Interchange.json"
    neutral_bytes = doc.to_json().encode()
    neutral.write_bytes(neutral_bytes)
    assert open_document(neutral, strict=True) == doc
    destination = work / "Protected.f3d"
    sentinel = b"occupied target for exact literal checks"
    destination.write_bytes(sentinel)
    refuse = command(("-m", "convert", "convert", neutral, destination, "--overwrite", "--json"), work, environment)
    assert refuse.returncode == 1 and not refuse.stdout
    assert "conversion-ready" in json.loads(refuse.stderr)["message"]
    assert destination.read_bytes() == sentinel and neutral.read_bytes() == neutral_bytes
    assert digest(candidate) == observed["candidate_sha256"]
    return {"case": row["case"], "request_sha256": digest(request_path), "candidate_sha256": digest(candidate),
            "exact": exact, "coordinates_offline_only": True, "native_archive_input_reads": 0,
            "sdk_cli_json_exact": True, "persisted_native_export_refused_without_mutation": True}


def refused(arguments, row, environment):
    request = row["request"]
    along, against = (float(request[key].removesuffix(" mm")) for key in ("along_expression", "against_expression"))
    assert along.hex() == row["along_input_mm_binary64"] and against.hex() == row["against_input_mm_binary64"]
    assert along != against and (along * 0.1).hex() == (against * 0.1).hex() == row["same_converted_cm_binary64"]
    _, request_path, candidate, process = invoke(arguments, row["case"], request, environment)
    assert process.returncode == 1 and not candidate.exists()
    assert row["diagnostic_fragment"] in process.stderr
    return {"case": row["case"], "request_sha256": digest(request_path), "same_converted_cm_binary64": row["same_converted_cm_binary64"],
            "distinct_input_mm_bits": [along.hex(), against.hex()], "diagnostic": process.stderr.strip(),
            "candidate_created": False}


def run(arguments):
    plan_path = ROOT / "Plan.json"
    assert digest(plan_path) == PLAN_SHA
    plan = json.loads(plan_path.read_bytes())
    assert digest(arguments.producer) == plan["producer_sha256"]
    verify_revision(arguments.sdk, plan["sdk_revision"], ("src/convert", "src/interchange"))
    sys.path.insert(0, str(arguments.sdk / "src"))
    import convert

    assert Path(convert.__file__).resolve().is_relative_to(arguments.sdk / "src")
    environment = {**os.environ, "PYTHONPATH": str(arguments.sdk / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
    arguments.output.mkdir()
    return {"producer_sha256": plan["producer_sha256"], "sdk_revision": plan["sdk_revision"], "plan_sha256": PLAN_SHA,
            "verification_sha256": digest(Path(__file__)), "python": sys.version.split()[0],
            "cases": [admitted(arguments, row, environment, convert.open_document) for row in plan["cases"]],
            "conversion_collision": refused(arguments, plan["collision"], environment),
            "vendor_loadable": False, "application_usable": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Audit the independently frozen literal V2 candidates.")
    for name in ("producer", "sdk", "output"):
        parser.add_argument("--" + name, type=lambda value: Path(value).resolve(), required=True)
    args = parser.parse_args()
    sys.stdout.buffer.write(json_bytes(run(args)))
