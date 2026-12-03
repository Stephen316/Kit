"""Replay the captured blue-control box contrast without qualifying or modifying it."""

import argparse
from copy import deepcopy
from hashlib import sha256
from inspect import getsourcefile
import json
import math
from pathlib import Path
import subprocess
import sys


SOURCE_SHA = "2b985771eeed0ed209ad2ff423dbe59170e82c7db50442a6cd927d6c3bea9336"
GOLDEN_SHA = "a0b6dbc5c1594d6c708763aee1e79853faa3522eb412ec678b6cc0adc08dd56e"
SUMMARY_SHA = "2d9a9cd71197a8cb59e315403d4e6545fc7a9601daffb914c46657bbd3c1fea1"
TASKS = {
    "ControlBefore": "ca8e863ed0b441c4a176360dcdc9630ead1d860254207eed70455d2022d55f5c",
    "ControlAfter": "149e41dafd354b031fc74240d9b485eda21ad5fc35035e9e32f0f793cfde3b60",
}
EXACT_CARRIERS = (
    "cap_plane_origins_cm_hex",
    "rim_centers_cm_hex",
    "seam_point_carriers_cm_hex",
)


def pinned(path, expected):
    raw = path.read_bytes()
    assert sha256(raw).hexdigest() == expected, path.name
    return raw


def read_states(directory):
    manifest = json.loads(pinned(directory / "EligibilitySummary.json", SUMMARY_SHA))
    assert manifest["eligibility_only"] is True
    assert manifest["public_conversion_qualified"] is False
    assert manifest["original_candidate_untouched_and_unopened"] is True
    result = {}
    for row in manifest["stages"]:
        phase = row["phase"]
        folder = directory / phase
        raw = pinned(folder / "NativeStage.json", row["native_stage_sha256"])
        dispatch = json.loads(pinned(folder / "Dispatch.json", row["dispatch_sha256"]))
        transfer = json.loads(pinned(folder / "Transport.json", row["transport_sha256"]))
        task = json.loads(pinned(folder / "Task.json", TASKS[phase]))
        stage = json.loads(raw)
        assert stage["stage"] == task["stage"] == phase
        assert stage["case"] == task["case"] and stage["application_build"] == task["build"] == "2706.1.17"
        assert stage["status"] == row["native_status"] == transfer["native_status"] == "failed"
        assert stage["failed_operation"] == "author_control" and not stage["archives"]
        assert stage["documents_before"] == stage["documents_after"] == 0
        assert stage["pid"] == transfer["pid"] and transfer["job"] == dispatch["job"]
        assert dispatch["task_sha256"] == TASKS[phase] and dispatch["source_sha256"] is None
        assert transfer["stage_sha256"] == row["native_stage_sha256"]
        assert transfer["artifacts"] == [{
            "name": "NativeStage.json", "size": len(raw), "sha256": row["native_stage_sha256"],
        }]
        birth_ns = (transfer["process_creation_filetime"] - 116444736000000000) * 100
        assert dispatch["submitted_utc_ns"] <= birth_ns < transfer["terminal_observed_utc_ns"]
        assert set(stage["observations"]) == {"authored"}
        result[phase] = (stage["observations"]["authored"], dispatch, transfer, row["native_stage_sha256"])
    before, after = (result[name] for name in TASKS)
    assert before[2]["pid"] != after[2]["pid"] and before[2]["job"] != after[2]["job"]
    assert before[2]["terminal_observed_utc_ns"] < after[1]["submitted_utc_ns"]
    return result


def diagnostic(check, *values):
    try:
        check(*values)
    except ValueError as error:
        return str(error)
    return None


def verify_observation(observation, request, golden, check_direct):
    from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckBody import CheckBody

    body, = observation["bodies"]
    geometry = observation["independent_geometry_channels"]
    expected_box = golden["bounding_box_native_cm_hex"]
    stations = tuple(map(float.fromhex, golden["exact_native_caps_cm"]))
    exact_z = stations[-1]
    measured_z = math.nextafter(exact_z, -math.inf)
    observed_box = deepcopy(expected_box)
    observed_box[1][2] = measured_z.hex()
    assert geometry["bbox_cm_hex"] == geometry["precise_bbox_cm_hex"] == observed_box
    assert [[value.hex() for value in body[key]] for key in ("min_cm", "max_cm")] == observed_box
    assert body["density_kg_per_cm3"] == 0.001415
    for carrier in EXACT_CARRIERS:
        assert geometry[carrier] == golden[carrier]
    assert geometry["rim_radii_cm_hex"] == [golden["rim_radius_cm_hex"]] * 2
    parameters = {parameter["name"]: parameter["expression"] for parameter in observation["parameters"]}
    assert parameters == golden["expected_expression"]
    shared = diagnostic(CheckBody, body, request, stations)
    assert shared is not None and "exact native body bounds" in shared, shared
    outcome = {"shared_refusal": shared, "observed_max_z": measured_z.hex(), "exact_max_z": exact_z.hex()}
    if check_direct is None:
        return outcome
    assert diagnostic(check_direct, observation, request) is None
    outcome["direct_captured_box_admitted"] = True
    mutations = {}
    for label, keys in (
        ("ordinary_box_only", ("bbox_cm_hex",)),
        ("precise_box_only", ("precise_bbox_cm_hex",)),
        ("both_boxes", ("bbox_cm_hex", "precise_bbox_cm_hex")),
    ):
        changed = deepcopy(observation)
        changed_geometry = changed["independent_geometry_channels"]
        for box_key in keys:
            changed_geometry[box_key][1][2] = (measured_z + 1e-4).hex()
        if "bbox_cm_hex" in keys:
            changed["bodies"][0]["max_cm"][2] = measured_z + 1e-4
            changed["literal_measurement"]["actual"]["cap_cm"]["body_bounds"][1] = (measured_z + 1e-4).hex()
        mutations[label] = diagnostic(check_direct, changed, request)
        assert mutations[label] is not None and "bound" in mutations[label].lower(), mutations[label]
    for carrier, literal_key in zip(
        EXACT_CARRIERS, ("planar_face_origins", "rim_curve_centers", "seam_vertex_positions"),
        strict=True,
    ):
        changed = deepcopy(observation)
        changed["independent_geometry_channels"][carrier][1][2] = measured_z.hex()
        changed["literal_measurement"]["actual"]["cap_cm"][literal_key][1] = measured_z.hex()
        error = diagnostic(check_direct, changed, request)
        assert error is not None and any(term in error.lower() for term in (
            "plane", "rim", "seam", "carrier", "geometry",
        )), error
        mutations[carrier] = error
    outcome["adversarial_refusals"] = mutations
    return outcome


def run(args):
    revision = subprocess.check_output(["git", "-C", str(args.sdk), "rev-parse", "HEAD"], text=True).strip()
    assert revision == args.sdk_revision, revision
    sys.path.insert(0, str(args.sdk / "src"))
    import convert
    from convert.adapters.Fusion.Authoring.SpanAdmission.ReadSpanSpec import ReadSpanSpec
    from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckBody import CheckBody
    from interchange import CadDocument

    assert Path(convert.__file__).resolve().is_relative_to(args.sdk / "src")
    check_direct = None
    modules = [CheckBody]
    if not args.shared_only:
        from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.DirectModern.CheckApiBox import CheckApiBox
        from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.DirectModern.CheckDirBox import CheckDirBox

        check_direct = CheckDirBox
        from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.DirectModern.CheckDirMass import CheckDirMass
        from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.Observation.CheckMeasures import CheckMeasures
        modules.extend((CheckApiBox, CheckDirBox, CheckDirMass, CheckMeasures))
    sources = {
        Path(getsourcefile(module)).relative_to(args.sdk).as_posix():
        sha256(Path(getsourcefile(module)).read_bytes()).hexdigest()
        for module in modules
    }
    source = pinned(args.source, SOURCE_SHA)
    golden = json.loads(pinned(args.golden, GOLDEN_SHA))["TargetBlueDiscovery"]["baseline"]
    request = ReadSpanSpec(CadDocument.from_json(source.decode()))
    assert request.Material.Density == 1415.0
    stages = read_states(args.controls)
    results = {
        phase: {"raw_stage_sha256": stage_digest, **verify_observation(observation, request, golden, check_direct)}
        for phase, (observation, _, _, stage_digest) in stages.items()
    }
    assert read_states(args.controls) == stages and pinned(args.source, SOURCE_SHA) == source
    for path, digest in sources.items():
        pinned(args.sdk / path, digest)
    return {
        "sdk_revision": revision,
        "sdk_source_sha256": sources,
        "source_sha256": SOURCE_SHA,
        "control_summary_sha256": SUMMARY_SHA,
        "captured_diagnostic_replay": True,
        "native_publication_qualified": False,
        "stages": results,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sdk", "source", "controls"):
        parser.add_argument("--" + name, type=lambda value: Path(value).resolve(), required=True)
    parser.add_argument("--golden", type=Path, default=Path(__file__).with_name("Golden.json"))
    parser.add_argument("--sdk-revision", required=True)
    parser.add_argument("--shared-only", action="store_true")
    values = run(parser.parse_args())
    print(json.dumps(values, indent=2, sort_keys=True, allow_nan=False))
