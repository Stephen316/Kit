from hashlib import sha256
from math import isclose, isfinite
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Records import read_record
from Acceptance.SketchIdentity.CreationOrder.VerifyPair import verify_pair
from Acceptance.SketchIdentity.OwnerScope import check_owners


def check_inventory(identity):
    if identity["schema"] not in {"kit-sketch-identity/1", "kit-sketch-identity/2", "kit-sketch-identity/3"} or identity["native_to_archive_bijection"] is not False or identity["native_acceptance"] != "not_established" or not identity["sketches"]:
        raise ValueError("identity inventory missing or overclaims qualification")
    owners = set()
    for sketch in identity["sketches"]:
        if not isinstance(sketch["owner"], str) or not sketch["owner"] or sketch["owner"] in owners:
            raise ValueError("sketch owner missing or repeated")
        owners.add(sketch["owner"])
        points = set()
        for point in sketch["points"]:
            key = entity_key(point)
            if key[0] != "point" or key in points:
                raise ValueError("point identity collision")
            points.add(key)
        segments = set()
        for segment in sketch["segments"]:
            key = entity_key(segment["entity"])
            if key[0] != "segment" or key in segments:
                raise ValueError("segment identity collision")
            segments.add(key)
            if segment["endpoint_status"] == "observed":
                if any(entity_key(segment[side]) not in points for side in ("start", "end")):
                    raise ValueError("line endpoint lacks native point membership")
            elif segment["endpoint_status"] != "unsupported_segment_kind":
                raise ValueError("endpoint observation lacks explicit status")
        for contour in sketch["contours"]:
            if any(entity_key(entity) not in segments for entity in contour["segments"]):
                raise ValueError("contour lacks native segment membership")
        if sketch["archive_handle_correspondence"] != "not_established":
            raise ValueError("inventory overclaims archive correspondence")
    if not identity["features"]:
        raise ValueError("feature inventory missing")


def entity_key(entity):
    pair = entity["id"]
    if not isinstance(pair, list) or len(pair) != 2 or any(type(value) is not int for value in pair):
        raise ValueError("native entity ID is not a typed pair")
    domain = entity["domain"]
    if domain not in {"point", "segment"} or (domain == "segment" and type(entity["type"]) is not int):
        raise ValueError("native identity domain missing")
    return domain, entity.get("type"), *pair


def verify(output, manifest):
    report_path = output / "SketchIdentity.json"
    report = read_record(report_path)
    owner = read_record(output / "sketch-identity-owner.json")
    native = read_record(output / "sketch-identity-native.json")
    startup = read_record(output / "sketch-identity-startup.json")
    attempts = startup.get("attempts")
    if (startup.get("max_attempts") != 1 or not isinstance(attempts, list) or len(attempts) != 1
        or attempts[0].get("attempt") != 1 or attempts[0].get("ready") is not True
        or attempts[0].get("pid") != native.get("pid") or attempts[0].get("created") != owner.get("created")
        or attempts[0].get("forced_owned_cleanup", False) is not False or "error" in attempts[0]):
        raise ValueError("identity requires one successful startup without cleanup or retry")
    if report.get("schema") != "kit-sketch-identity-observation/1" or report.get("manifest_sha256") != sha256(manifest.read_bytes()).hexdigest():
        raise ValueError("identity observation belongs to another request")
    if report.get("native_to_archive_bijection") is not False or report.get("native_acceptance") != "not_established":
        raise ValueError("identity observation overclaims qualification")
    if (type(owner.get("native_exit_code")) is not int or owner["native_exit_code"] != 0
        or owner.get("owned_process_exit_observed") is not True or owner.get("forced_owned_cleanup") is not False
        or owner.get("unrelated_processes_preserved") is not True or owner.get("pid") != native.get("pid") or report.get("process_id") != native.get("pid")
        or native.get("initial_documents") != 0 or native.get("background_control") is not True or native.get("normal_exit_requested") is not True
        or native.get("cleanup_errors") != [] or "failure" in native):
        raise ValueError("identity readback lacks a healthy owned native exit")
    before, after = report["healthy_control_before"], report["healthy_control_after"]
    if before["native_sha256"] != after["native_sha256"] or before["body_count"] != after["body_count"] or before["body_count"] <= 0:
        raise ValueError("identity controls disagree")
    for left, right in [(before["volume_mm3"], after["volume_mm3"]), *zip(before["center_of_mass_mm"], after["center_of_mass_mm"], strict=True)]:
        if not isfinite(left) or not isfinite(right) or not isclose(left, right, rel_tol=1e-9, abs_tol=1e-6):
            raise ValueError("identity control measurements disagree")
    if before["volume_mm3"] <= 0 or len(before["center_of_mass_mm"]) != 3:
        raise ValueError("identity controls are not quantitative")
    request = read_record(manifest)
    authoring = request.get("schema") == "kit-sketch-creation-order-request/1"
    if authoring:
        samples = verify_pair(output, request, report["results"])
    else:
        samples = request["samples"]
        if request.get("role") != "discovery" or not 1 <= len(samples) <= 2 or any(sample["role"] != "discovery" or sample["recipe"] not in {"P01", "P03", "P04"} for sample in samples):
            raise ValueError("identity manifest exceeds discovery admission")
    if [row["source_sha256"] for row in report["results"]] != [row["sha256"] for row in samples]:
        raise ValueError("identity sample roster differs")
    for sample, result in zip(samples, report["results"], strict=True):
        if sha256(Path(sample["path"]).read_bytes()).hexdigest() != sample["sha256"]:
            raise ValueError("retained discovery source changed")
        check_owners(result["identity"], result.get("author_returned_identity", []))
        check_inventory(result["identity"])
    return {"observation_sha256": sha256(report_path.read_bytes()).hexdigest(), "samples": len(samples),
        "native_inventory_recorded": True, "native_to_archive_bijection": False, "native_acceptance": "not_established"}


if __name__ == "__main__":
    import argparse
    import json
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    args = parser.parse_args()
    try:
        print(json.dumps(verify(args.output, args.manifest)))
    except Exception as error:
        print(json.dumps({"error_class": type(error).__name__}), file=sys.stderr)
        sys.exit(1)
