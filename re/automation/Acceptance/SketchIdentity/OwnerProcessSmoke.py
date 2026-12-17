import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    folder = parser.parse_args().output.resolve(strict=True)
    source = folder / "Protocol.fixture"
    source.write_bytes(b"sanitized non CAD owner scope protocol fixture")
    digest = sha256(source.read_bytes()).hexdigest()
    manifest = folder / "Manifest.json"
    manifest.write_text(json.dumps(dict(role="discovery", samples=[dict(role="discovery", recipe="P03", path=str(source), sha256=digest)])))

    def scope(owner, source="ISketchPoint.GetSketch/QueryInterface:IFeature"):
        return dict(status="observed", source=source, feature_name=owner, feature_type="OriginProfileFeature" if owner == "Origin" else "ProfileFeature")

    def point(owner, number):
        return dict(domain="point", id=[1, number], owner_scope=scope(owner), sketch_reference=dict(status="observed", token="opaque_fixture"))

    points = [point("Profile", number) for number in (1, 2)]
    segment = dict(domain="segment", type=0, id=[1, 1], owner_scope=scope("Profile", "ISketchSegment.GetSketch/QueryInterface:IFeature"))
    origin = point("Origin", 1)
    profile = dict(owner="Profile", owner_scope=scope("Profile", "ISketch/QueryInterface:IFeature"), points=points,
        segments=[dict(entity=segment, endpoint_status="observed", start=deepcopy(points[0]), end=deepcopy(points[1]))],
        relations=[dict(type=9, operands=[deepcopy(points[0]), deepcopy(origin)])],
        contours=[dict(kind="contour", owner_scope=scope("Profile", "ISketchContour.Sketch/QueryInterface:IFeature"), segments=[deepcopy(segment)])], regions=[], archive_handle_correspondence="not_established")
    identity = dict(schema="kit-sketch-identity/2", document_scope="containing_result.source_sha256", native_to_archive_bijection=False, native_acceptance="not_established",
        features=[dict(name="Profile", type="ProfileFeature"), dict(name="Origin", type="OriginProfileFeature")],
        sketches=[profile, dict(owner="Origin", owner_scope=scope("Origin", "ISketch/QueryInterface:IFeature"), points=[origin], segments=[], relations=[], contours=[], regions=[], archive_handle_correspondence="not_established")])
    control = dict(native_sha256=digest, body_count=1, volume_mm3=1., center_of_mass_mm=[0., 0., 0.])
    report = dict(schema="kit-sketch-identity-observation/1", manifest_sha256=sha256(manifest.read_bytes()).hexdigest(), process_id=7,
        native_to_archive_bijection=False, native_acceptance="not_established", healthy_control_before=control, healthy_control_after=control, results=[dict(source_sha256=digest, identity=identity)])
    receipts = {"sketch-identity-owner.json": dict(pid=7, created=123, owned_process_exit_observed=True, forced_owned_cleanup=False, unrelated_processes_preserved=True, native_exit_code=0),
        "sketch-identity-native.json": dict(pid=7, initial_documents=0, background_control=True, normal_exit_requested=True, cleanup_errors=[]),
        "sketch-identity-startup.json": dict(max_attempts=1, attempts=[dict(attempt=1, ready=True, pid=7, created=123)])}
    for name, value in receipts.items():
        (folder / name).write_text(json.dumps(value))
    checks = 0

    def invoke(value, expected=0, returned=None):
        nonlocal checks
        report["results"][0]["identity"] = value
        report["results"][0]["author_returned_identity"] = returned or []
        (folder / "SketchIdentity.json").write_text(json.dumps(report))
        result = subprocess.run([sys.executable, "-B", str(Path(__file__).with_name("Verify.py")), "--output", str(folder), "--manifest", str(manifest)], capture_output=True, text=True, timeout=30)
        assert result.returncode == expected, (result.stdout, result.stderr)
        checks += 1

    invoke(identity)
    early = point("InitialProfile", 1)
    returned = [dict(returned_entity=deepcopy(segment), returned_start=early, returned_end=deepcopy(early))]
    returned[0]["returned_entity"]["owner_scope"]["feature_name"] = "InitialProfile"
    invoke(identity, returned=returned)
    returned[0]["returned_start"]["owner_scope"]["status"] = "missing_sketch"
    invoke(identity, 1, returned)
    changed = deepcopy(identity)
    changed["sketches"][0]["relations"][0]["operands"].append(dict(domain="external_or_unsupported", owner_scope=dict(status="unsupported_entity", source="unsupported")))
    invoke(changed)
    for status in ("missing_sketch", "feature_interface_unavailable", "feature_metadata_unavailable", "api_error"):
        changed = deepcopy(identity)
        missing = dict(status=status, source="ISketchPoint.GetSketch/QueryInterface:IFeature")
        if status == "api_error":
            missing.update(stage="query_feature", error_class="COMException", hresult=-2147467262)
        changed["sketches"][0]["relations"][0]["operands"][1]["owner_scope"] = missing
        invoke(changed)
        missing["feature_name"] = "Origin"
        invoke(changed, 1)
    for target in ("points", "start", "end", "contour", "operand", "sketch"):
        changed = deepcopy(identity)
        sketch = changed["sketches"][0]
        value = {"points": sketch["points"][0], "start": sketch["segments"][0]["start"], "end": sketch["segments"][0]["end"],
            "contour": sketch["contours"][0]["segments"][0], "operand": sketch["relations"][0]["operands"][0], "sketch": sketch}[target]
        value["owner_scope"]["feature_type"] = "FabricatedFeature"
        invoke(changed, 1)
    changed = deepcopy(identity)
    changed["sketches"][0]["segments"][0]["start"] = deepcopy(origin)
    invoke(changed, 1)
    changed = deepcopy(identity)
    changed["sketches"][0]["relations"][0]["operands"][1]["owner_scope"]["source"] = "token_equality"
    invoke(changed, 1)
    changed = deepcopy(identity)
    changed["schema"] = "kit-sketch-identity/1"
    invoke(changed, 1)
    changed = deepcopy(identity)
    del changed["document_scope"]
    invoke(changed, 1)
    print(json.dumps(dict(protocol_checks=checks, native_executed=False)))


if __name__ == "__main__":
    main()
