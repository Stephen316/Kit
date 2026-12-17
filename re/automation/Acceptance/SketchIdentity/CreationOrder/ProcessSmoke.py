import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from Acceptance.SketchIdentity.CreationOrder.Contract import planned_sequence


def invoke(command, expected=0):
    result = subprocess.run(command, capture_output=True, text=True, timeout=90)
    assert result.returncode == expected, (result.stdout, result.stderr)
    return result


def write(path, value):
    path.write_text(json.dumps(value), encoding="utf-8")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[5]
    folder = args.output.resolve(strict=True)
    revision = invoke(["git", "-C", str(root), "rev-parse", "HEAD"]).stdout.strip()
    python = [sys.executable, "-B"]
    tool = Path(__file__).with_name("Prepare.py")
    command = [*python, str(tool), "--revision", revision, "--resource", "application:solidworks:catalogue", "--output", str(folder / "Plan")]
    invoke(command)
    job = json.loads((folder / "Plan/Job.json").read_bytes())
    assert job["kind"] == "capture.sketch-creation-order.solidworks" and job["max_attempts"] == 1
    assert set(job["inputs"]) == {"request"} and job["tool_version"] == revision
    receipt = json.loads((folder / "Plan/SourceReceipt.json").read_bytes())
    assert receipt["native_executed"] is False
    assert receipt["planned_sequences"] == [planned_sequence(False, False), planned_sequence(True, False)]
    invoke(command, 1)
    command[-1] = str(folder / "Reversed")
    invoke([*command, "--reverse-second"])
    assert json.loads((folder / "Reversed/SourceReceipt.json").read_bytes())["planned_sequences"][1] == planned_sequence(True, True)
    asset = root / "re/solidworks/examples/.SLDPRT/example.SLDPRT"
    write(folder / "Host.json", {"interop_assembly": str(asset), "executable": str(asset), "verification_mode": "fresh_process", "native_environment": {}})
    invoke([*python, str(tool.parent.parent / "Configure.py"), "--host", str(folder / "Host.json"), "--revision", revision, "--output", str(folder / "Run")])
    config = json.loads((folder / "Run/Supervisor.json").read_bytes())
    registry = json.loads((folder / "Run/Registry.json").read_bytes())
    assert config["pools"]["authoring-solidworks"]["max_sessions"] == 1
    assert registry["runners"][job["kind"]]["pool"] == "authoring-solidworks"
    controller = [*python, str(root / "re/automation/Controller.py"), "--store", str(folder / "Store")]
    for arguments in (["init", "--max-running", "1"], ["bind-batch", str(folder / "Plan/Bindings.json")], ["submit", str(folder / "Plan/Job.json")]):
        invoke([*controller, *arguments])
    manifest = folder / "Plan/Request.json"
    request = json.loads(manifest.read_bytes())
    results = []
    for index in range(2):
        name = "CreationOrder" + ("A" if index == 0 else "B") + ".SLDPRT"
        (folder / name).write_bytes(b"not CAD protocol fixture " + str(index).encode())
        digest = hashlib.sha256((folder / name).read_bytes()).hexdigest()
        points = [dict(domain="point", id=[1, number]) for number in range(4)]
        segments = [dict(domain="segment", type=0, id=[2, number]) for number in range(4)]
        relations = [dict(type=kind) for kind in [1, 1, 4, 4, 5, 5, 9, 9, 9, 9, 17]]
        sketch = dict(name="RectangleSketch", fully_defined=True, constraint_status=3, entities=[dict(type=0, construction=False)] * 4, section_area_mm2=943, relations=relations)
        features = [dict(name="RectangleSketch", dimensions=[dict(name="width_mm", system_value=.041, driven_state=2), dict(name="height_mm", system_value=.023, driven_state=2)], suppressed=False, error_code=0, warning=False), dict(name="BlindBoss", dimensions=[dict(name="depth_mm", system_value=.012, driven_state=2)], suppressed=False, error_code=0, warning=False)]
        identity = dict(schema="kit-sketch-identity/1", native_to_archive_bijection=False, native_acceptance="not_established", features=[dict(name="Origin",type="OriginProfileFeature"),dict(name="RectangleSketch",type="ProfileFeature"),dict(name="BlindBoss",type="Boss")], sketches=[dict(owner="RectangleSketch", points=points, segments=[dict(entity=segments[number], start=points[number], end=points[(number+1)%4], endpoint_status="observed") for number in range(4)], contours=[dict(segments=segments)], archive_handle_correspondence="not_established")])
        origin = dict(owner="Origin", points=[dict(domain="point",id=[0,0])], segments=[], contours=[], relations=[], regions=[], archive_handle_correspondence="not_established")
        identity["sketches"].insert(0 if index == 0 else 1, origin)
        plan = planned_sequence(index == 1, False)
        results.append(dict(sample="A" if index == 0 else "B", file=name, source_sha256=digest, planned_sequence=plan, author_returned_identity=[dict(logical_edge=row["logical_edge"], returned_entity=segments[row["logical_edge"]], returned_start=points[row["logical_edge"]], returned_end=points[(row["logical_edge"]+1)%4]) for row in plan], measurements=dict(body_count=1, volume_mm3=11316, center_of_mass_mm=[33.5, 28.5, 6], sketches=[sketch], equations=[], feature_tree=features), identity=identity))
    control = dict(native_sha256="a"*64, body_count=1, volume_mm3=1., center_of_mass_mm=[0.,0.,0.])
    report = dict(schema="kit-sketch-identity-observation/1", manifest_sha256=hashlib.sha256(manifest.read_bytes()).hexdigest(), process_id=7, native_to_archive_bijection=False, native_acceptance="not_established", healthy_control_before=control, healthy_control_after=control, results=results)
    write(folder / "sketch-identity-owner.json", dict(pid=7, created=123, owned_process_exit_observed=True, forced_owned_cleanup=False, unrelated_processes_preserved=True, native_exit_code=0))
    write(folder / "sketch-identity-native.json", dict(pid=7, initial_documents=0, background_control=True, normal_exit_requested=True, cleanup_errors=[]))
    write(folder / "sketch-identity-startup.json", dict(max_attempts=1, attempts=[dict(attempt=1, ready=True, pid=7, created=123)]))
    verify = [*python, str(tool.parent.parent / "Verify.py"), "--output", str(folder), "--manifest", str(manifest)]
    write(folder / "SketchIdentity.json", report)
    invoke(verify)
    origin = next(row for row in results[1]["identity"]["sketches"] if row["owner"] == "Origin")
    origin["points"].append(dict(domain="point",id=[0,1]))
    write(folder / "SketchIdentity.json", report)
    invoke(verify, 1)
    origin["points"].pop()
    authored = next(row for row in results[1]["identity"]["sketches"] if row["owner"] == "RectangleSketch")
    authored["owner"] = "WrongOwner"
    write(folder / "SketchIdentity.json", report)
    invoke(verify, 1)
    authored["owner"] = "RectangleSketch"
    for field, altered in (("volume_mm3", 1), ("body_count", 0), ("center_of_mass_mm", [0,0,0])):
        prior = results[1]["measurements"][field]
        results[1]["measurements"][field] = altered
        write(folder / "SketchIdentity.json", report)
        invoke(verify, 1)
        results[1]["measurements"][field] = prior
    results[1]["planned_sequence"] = planned_sequence(False, False)
    write(folder / "SketchIdentity.json", report)
    invoke(verify, 1)
    results[1]["planned_sequence"] = planned_sequence(True, False)
    results[1]["measurements"]["sketches"][0]["relations"].pop()
    write(folder / "SketchIdentity.json", report)
    invoke(verify, 1)
    print(json.dumps({"native_executed": False, "controller_intake": "passed", "protocol_fixtures": "passed", "retained_outputs": True}))


if __name__ == "__main__":
    main()
