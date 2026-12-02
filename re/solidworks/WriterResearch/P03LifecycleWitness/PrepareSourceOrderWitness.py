"""Prepare private SOLIDWORKS witness plans without invoking the native application."""

import argparse
import hashlib
import json
import math
import os
from pathlib import Path
import subprocess
import sys


REPLAY_REVISION = "6666c84e819b6de6d5affabff86057c75fbfa2bf"
BUILD = "34.4.1.1011"
IMAGE = "200ac2597814daaead89c1de698a45341850fa2fe0d8c094debb316009e7ea7f"
REQUEST = "d460d8352b7e34526a5e95d451d5671454d8b30d8ef96e5adf90111d67812a49"
CANDIDATE = "29b581feaf693b2a5e38e2f8bac70d2f3ab2b7f3f4f56be104e64701e0c0a62a"
CONTROL = "21624e4c194c8c7efd93df680fde35819e605fd9d26a710384accea24b62f5a5"
MEASUREMENTS = "7d39e0e206340b1c699969064cb343f9ec3b66bd530b98e1bb6498367f6aba85"
CAPTURE = Path("re/automation/PairedCaptures/P03/solidworks-db1390476325")
AXES = ("width", "height", "depth")


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def publish_json(path, record):
    with path.open("x", encoding="utf-8", newline="\n") as output:
        json.dump(record, output, indent=2, sort_keys=True, allow_nan=False)
        output.write("\n")
    return digest(path)


def profile(dimensions):
    width, height, depth = (value / 1000 for value in dimensions)
    return {
        "corners_m": [[0, 0, 0], [width, 0, 0], [width, height, 0], [0, height, 0]],
        "depth_m": abs(depth),
        "direction": [0, 0, 1 if depth > 0 else -1],
    }


def shapes(dimensions, edit_sizes):
    result = {"baseline": profile(dimensions)}
    for slot, axis in enumerate(AXES):
        edited = list(dimensions)
        edited[slot] = math.copysign(edit_sizes[slot], dimensions[slot])
        result[axis] = profile(edited)
    return result


def check_stock_measurements(capture, verifier):
    path = capture / "measurements.json"
    require(digest(path) == MEASUREMENTS, "independent stock observations differ")
    record = json.loads(path.read_bytes())
    require(record["executable_file_version"] == BUILD, "stock build differs")
    observed = record["observations"]
    expected = shapes((40, 20, 10), (41, 23, 12))
    observations = [("baseline", observed["baseline"])]
    for axis, edit in zip(AXES, observed["edits"], strict=True):
        require(edit["parameter"] == f"{axis}_mm", "stock edit order differs")
        observations.extend(((axis, edit["edited"]), ("baseline", edit["restored"])))
    for axis, observation in observations:
        _, volume, center = verifier.ShapeMeasures(expected[axis])
        require(observation["body_count"] == 1, "stock observation lost its solid")
        verifier.CheckNear(observation["volume_mm3"] / 10**9, volume, 1e-14)
        verifier.CheckPoint([value / 1000 for value in observation["center_of_mass_mm"]], center)
    return expected


def publish_plan(folder, control, report, history, expected, verifier):
    control_target = folder / "Control.SLDPRT"
    with control_target.open("xb") as output:
        output.write(control.read_bytes())
    plan = {
        "schema": 1,
        "scope": verifier.WitnessScope,
        "source_revision": REPLAY_REVISION,
        "build": BUILD,
        "image_sha256": IMAGE,
        "candidate_sha256": digest(folder / "Candidate.SLDPRT"),
        "generation_sha256": publish_json(folder / "Generation.json", report),
        "control": {"sha256": CONTROL, "volume_m3": 8e-6, "centroid_m": [0.02, 0.01, 0.005]},
        "history": history,
        "drivers": [f"{axis}_mm" for axis in AXES],
        "shapes": expected,
    }
    plan_pin = publish_json(folder / "Plan.json", plan)
    verdict = verifier.VerifyWitness(folder, plan_pin, None, None)
    require(not verdict["native_observations_verified"], "offline preparation claimed native measurement")
    return {
        **verdict,
        "generation_sha256": plan["generation_sha256"],
        "measurements": {
            name: dict(zip(("dimensions_m", "volume_m3", "centroid_m"), verifier.ShapeMeasures(shape), strict=True))
            for name, shape in expected.items()
        },
    }


def prepare(replay, specimen, collector, output):
    git = ("git", "--no-replace-objects", "-C", str(replay))
    revision = subprocess.check_output((*git, "rev-parse", "HEAD"), text=True, timeout=15).strip()
    require(revision == REPLAY_REVISION, "use the pinned source-order replay checkout")
    subprocess.run((*git, "diff", "--quiet", "HEAD", "--", "src", "tests", "re"), check=True, timeout=15)
    control = replay / CAPTURE / "P03-solidworks-baseline-b.SLDPRT"
    request = specimen / "Request.json"
    require(digest(request) == REQUEST, "P03 request differs")
    require(digest(specimen / "SourceOrder.SLDPRT") == CANDIDATE, "P03 specimen differs")
    require(digest(control) == CONTROL, "P03 stock control differs")

    sys.path[:0] = [str(replay / "src"), str(replay), str(collector / "re/automation")]
    os.environ["PYTHONPATH"] = os.pathsep.join((str(replay / "src"), str(replay)))
    import VerifySolidWorksBossWitness as verifier
    from tests.Research.Archives.BossIntent.Candidate.RunCandidate import RunCandidate
    from tests.Research.Archives.SolidWorksFreshBossTests import RunPortable

    expected = check_stock_measurements(replay / CAPTURE, verifier)
    output.mkdir(exist_ok=False)
    exact = output / "SourceOrder"
    exact.mkdir()
    part = exact / "Candidate.SLDPRT"
    result = RunCandidate(request, REQUEST, part, PreserveKeywordOrder=True)
    require(result.returncode == 0, result.stderr)
    report = json.loads(result.stdout)["result"]
    require(report["request_sha256"] == REQUEST and digest(part) == CANDIDATE, "P03 replay produced different bytes")
    packets = {
        "SourceOrder": publish_plan(exact, control, report["candidate"], ["RectangleSketch", "BlindBoss"], expected, verifier)
    }

    intent_path = Path(__file__).with_name("HoldoutIntents.json")
    refusals = {}
    for intent in json.loads(intent_path.read_bytes()):
        width, height, depth = intent["dimensions_mm"]
        case = {**intent, "right": False, "centre_m": [value / 2000 for value in (width, height, depth)]}
        folder = output / case["title"]
        folder.mkdir()
        candidate = folder / "Candidate.SLDPRT"
        generated = RunPortable(case, candidate)
        refusal = intent.get("refusal")
        if refusal is not None:
            require(generated.returncode == 1 and refusal in generated.stderr and not candidate.exists(), "holdout refusal changed: " + generated.stderr)
            refusals[case["title"]] = {"status": "refused_without_output", "reason": refusal}
            continue
        require(generated.returncode == 0, generated.stderr)
        packets[case["title"]] = publish_plan(
            folder,
            control,
            json.loads(generated.stdout),
            ["Construction outline", "Pad"],
            shapes(case["dimensions_mm"], case["edit_sizes_mm"]),
            verifier,
        )

    subprocess.run((*git, "diff", "--quiet", "HEAD", "--", "src", "tests", "re"), check=True, timeout=15)
    require(digest(request) == REQUEST and digest(specimen / "SourceOrder.SLDPRT") == CANDIDATE, "P03 specimen changed during preparation")
    result = {
        "request_sha256": REQUEST,
        "stock_measurements_sha256": MEASUREMENTS,
        "holdout_intents_sha256": digest(intent_path),
        "verifier_sha256": digest(Path(verifier.__file__)),
        "packets": packets,
        "refusals": refusals,
    }
    publish_json(output / "OfflinePlanVerification.json", result)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--replay-root", type=Path, required=True)
    parser.add_argument("--specimen", type=Path, required=True)
    parser.add_argument("--collector-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = prepare(args.replay_root.resolve(), args.specimen.resolve(), args.collector_root.resolve(), args.output.resolve())
    print(json.dumps(result, sort_keys=True))


if __name__ == "__main__":
    main()
