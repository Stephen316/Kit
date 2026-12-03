import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import traceback

from CheckModel import check_document, check_typed
from Corrupt import corrupt_owner
from Expectations import golden


ROOT = Path(__file__).resolve().parent
PROCESS = ROOT.parent / "SourceFree"
PLAN_SHA = "5a0dc9e08a66b7d2087d07391917dcc14ecc2386cda1dabffca810b3dc5ada64"
GOLDEN_SHA = "95ed0f9c5be6d7163e9387f487f495ebf447a88730584ad8b198e4b81a6da271"
sys.path.insert(0, str(PROCESS))
from Verify import command, digest, verify_revision


def json_bytes(value):
    return (json.dumps(value, indent=2, allow_nan=False, sort_keys=True) + "\n").encode()


def redact(message, arguments):
    for path in (arguments.output, arguments.producer.parent, arguments.sdk, ROOT):
        message = message.replace(str(path), path.name)
    return message


def sdk_refusal(open_document, path, diagnostic):
    try:
        open_document(path, strict=True)
    except ValueError as error:
        assert diagnostic in str(error), str(error)
        return str(error)
    raise ValueError(f"strict SDK accepted malformed owner archive {path.name}")


def check_refusals(directory, payload, env, open_document):
    results = {}
    for case, diagnostic in (("owner", "parameter owner is inconsistent"),
                             ("reciprocal", "binding is not reciprocal")):
        broken = directory / (case + ".f3d")
        broken.write_bytes(corrupt_owner(payload, case))
        sdk_message = sdk_refusal(open_document, broken, diagnostic)
        output = directory / (case + ".json")
        process = command(("-m", "convert", "decode", broken, "--output", output), directory, env)
        assert process.returncode == 1 and not output.exists(), process.stderr
        assert diagnostic in process.stderr and "Traceback" not in process.stderr, process.stderr
        results[case] = {"candidate_sha256": digest(broken), "sdk": sdk_message,
                         "cli": process.stderr.strip(), "output_created": False}
    return results


def control_packet(case, row, candidate_hash, request_hash, material, style, parameter):
    request = case["request"]
    signed = -1 if request["mode"] == "reverse" else 1
    states = {}
    for label, amount in (("baseline", request["distance_mm"]), ("edited", case["edit_mm"]),
                          ("restored", request["distance_mm"])):
        shape = row["edited" if label == "edited" else "baseline"]
        states[label] = {
            "driver_value_mm": signed * amount,
            "bounds_cm": [[value / 10 for value in bound] for bound in shape["bounds_mm"]],
            "center_cm": [value / 10 for value in shape["center_mm"]],
            "volume_cm3": shape["volume_mm3"] / 1000,
            "area_cm2": shape["area_mm2"] / 100,
            "mass_kg": shape["mass_kg"],
        }
    return {
        "candidate_sha256": candidate_hash, "request_sha256": request_hash, "same_model": request,
        "driver": {"name": parameter.name, "role": "AlongDistance", "unit": "mm",
                   "baseline_restore_expression": parameter.expression.source},
        "material_match": {**material, **style},
        "states": states,
        "expected_native_solid": {"bodies": 1, "solid": True, "faces": 3, "edges": 2, "vertices": 2},
        "timeline": ["Circle sketch", "Circular symmetric extrusion" if signed > 0 else "Circular reverse extrusion"],
        "request_status": "unmeasured",
        "native_control": "Independently author the same model and effective material. Measure exact physical and appearance names/IDs and density in both fresh bracketing controls.",
    }


def check_case(arguments, case, shape, material, env, open_document, result):
    directory = arguments.output / case["case"]
    directory.mkdir()
    request = directory / "Request.json"
    authored = case["request"]
    wire = authored if authored["mode"] != "reverse" else {
        **authored, "mode": "one_sided_reverse", "distance_mm": -authored["distance_mm"]
    }
    request.write_bytes(json_bytes(wire))
    candidate = directory / "Candidate.f3d"
    producer = command((PROCESS / "RunGuarded.py", arguments.producer, request, candidate), directory, env)
    result["request_sha256"] = digest(request)
    result["generation_exit"] = producer.returncode
    if producer.returncode:
        result["generation_stdout"] = redact(producer.stdout.strip(), arguments)
        result["generation_stderr"] = redact(producer.stderr.strip(), arguments)
        raise ValueError("guarded producer refused the request")
    receipt = json.loads(producer.stdout)
    candidate_hash = digest(candidate)
    assert receipt["request_sha256"] == digest(request) and receipt["candidate_sha256"] == candidate_hash
    assert receipt["vendor_loadable"] is receipt["application_usable"] is False
    result["candidate_sha256"] = candidate_hash
    result["native_archive_input_reads"] = 0
    document = open_document(candidate, strict=True)
    assert document.source.sha256 == candidate_hash
    parameter = check_document(document, authored, shape["baseline"], result["physical_metrics"])
    roots, style = check_typed(candidate.read_bytes(), authored, shape["baseline"], result["physical_metrics"])
    result["typed_snapshot_roots"] = roots
    cli_json = directory / "Decoding.json"
    decode = command(("-m", "convert", "decode", candidate, "--output", cli_json), directory, env)
    assert decode.returncode == 0, decode.stderr
    record = json.loads(cli_json.read_bytes())
    assert record["layer"] == "neutral" and record["partial"] is False
    assert type(document).from_json(json.dumps(record["document"])) == document
    inter = directory / "Interchange.json"
    inter_bytes = document.to_json().encode()
    inter.write_bytes(inter_bytes)
    assert open_document(inter, strict=True) == document
    destination = directory / "Protected.f3d"
    sentinel = b"expected original destination"
    destination.write_bytes(sentinel)
    refusal = command(("-m", "convert", "convert", inter, destination, "--overwrite", "--json"), directory, env)
    assert refusal.returncode == 1 and not refusal.stdout
    diagnostic = json.loads(refusal.stderr)["message"]
    assert "conversion-ready" in diagnostic
    assert destination.read_bytes() == sentinel and inter.read_bytes() == inter_bytes
    result.update(sdk_cli_json_exact=True, persisted_export_refusal=diagnostic, destination_unchanged=True)
    result["malformed_owner_refusals"] = check_refusals(directory, candidate.read_bytes(), env, open_document)
    assert digest(candidate) == candidate_hash
    result["readiness_request"] = control_packet(case, shape, candidate_hash, digest(request), material, style, parameter)


def run(arguments):
    assert digest(arguments.producer) == arguments.producer_sha
    verify_revision(arguments.sdk, arguments.sdk_revision, ("src/convert", "src/interchange"))
    plan_path = ROOT / "Plan.json"
    golden_path = ROOT / "Golden.json"
    assert digest(plan_path) == PLAN_SHA and digest(golden_path) == GOLDEN_SHA
    plan, expected = (json.loads(path.read_bytes()) for path in (plan_path, golden_path))
    assert expected == golden(), "analytic expectation source no longer reproduces the frozen receipt"
    sys.path.insert(0, str(arguments.sdk / "src"))
    import convert

    assert Path(convert.__file__).resolve().is_relative_to(arguments.sdk / "src")
    env = {**os.environ, "PYTHONPATH": str(arguments.sdk / "src"), "PYTHONDONTWRITEBYTECODE": "1"}
    arguments.output.mkdir()
    report = {
        "plan_sha256": PLAN_SHA, "golden_sha256": GOLDEN_SHA, "producer_sha256": arguments.producer_sha,
        "producer_dependency_sha256": {
            candidate.name: digest(candidate) for candidate in arguments.producer.parent.glob("*.py")
            if candidate.name in ("Generate.py", "DirectOwned.py", "Snapshot.py", "Verify.py")
        },
        "sdk_revision": arguments.sdk_revision, "python": sys.version.split()[0], "cases": [],
        "runner_sha256": digest(Path(__file__)), "physical_check_sha256": digest(ROOT / "CheckModel.py"),
        "corruption_sha256": digest(ROOT / "Corrupt.py"), "source_guard_sha256": digest(PROCESS / "RunGuarded.py"),
        "vendor_loadable": False, "application_usable": False,
    }
    for case in plan["cases"]:
        result = {"case": case["case"], "held_out": case["held_out"], "mode": case["request"]["mode"]}
        report["cases"].append(result)
        if result["mode"] not in arguments.mode:
            result["status"] = "reserved"
            continue
        result["physical_metrics"] = {}
        try:
            check_case(arguments, case, expected[case["case"]], plan["material_control"], env, convert.open_document, result)
            result["status"] = "offline_verified"
        except Exception as error:
            frame = traceback.extract_tb(error.__traceback__)[-1]
            result.update(status="refused", error=redact(str(error), arguments),
                          exception=type(error).__name__, check=f"{Path(frame.filename).name}:{frame.lineno}")
    raw = json_bytes(report)
    (arguments.output / "Receipt.json").write_bytes(raw)
    print(json.dumps({"status": {item["case"]: item["status"] for item in report["cases"]},
                      "receipt_sha256": sha256(raw).hexdigest()}, sort_keys=True))
    return int(any(item["status"] == "refused" for item in report["cases"]))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate an independently frozen model-only Fusion span producer.")
    for option in ("producer", "sdk", "output"):
        parser.add_argument("--" + option, type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--producer-sha", required=True)
    parser.add_argument("--sdk-revision", required=True)
    parser.add_argument("--mode", action="append", required=True, choices=["symmetric_full", "symmetric_half", "reverse"])
    raise SystemExit(run(parser.parse_args()))
