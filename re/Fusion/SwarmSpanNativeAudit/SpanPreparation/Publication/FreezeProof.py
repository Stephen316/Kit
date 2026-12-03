"""Package existing native span evidence without changing its measured bytes."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Sdk import select_runtime


def digest(payload):
    return sha256(payload).hexdigest()


def read(path, expected=None):
    raw = path.read_bytes()
    if expected is not None and digest(raw) != expected:
        raise ValueError(f"{path.name} does not match the frozen digest")
    return raw


def json_bytes(record):
    return (json.dumps(record, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def package(args):
    from convert.adapters.Fusion.Authoring.SpanMeasurement.NativeProof.ProofArtifacts import KSpanArtifacts
    from interchange import CadDocument

    packet = json.loads(read(args.intake, args.intake_sha256))
    matches = [item for item in packet["cases"] if item["case"] == args.case]
    if len(matches) != 1:
        raise ValueError("the intake must identify exactly one case")
    row, = matches
    source = read(Path(row["model_path"]), row["model_sha256"])
    candidate = read(Path(row["candidate_path"]), row["candidate_sha256"])
    model = CadDocument.from_json(source.decode("utf-8"))
    model_digest = digest(model.to_json(indent=None).encode("utf-8"))
    candidate_digest = digest(candidate)
    exports = {
        "ControlBefore.f3d": ("ControlBefore", "Control.f3d"),
        "Probe1Edited.f3d": ("Probe1Candidate", "Edited.f3d"),
        "Probe1Restored.f3d": ("Probe1Candidate", "Restored.f3d"),
        "Probe2Edited.f3d": ("Probe2Candidate", "Edited.f3d"),
        "Probe2Restored.f3d": ("Probe2Candidate", "Restored.f3d"),
        "ControlAfter.f3d": ("ControlAfter", "Control.f3d"),
    }
    artifacts = {}
    dispatch_pins = {}
    observed_builds = set()
    observed_executables = set()
    for name in KSpanArtifacts:
        if name == "Intake.json":
            continue
        if name in exports:
            stage, filename = exports[name]
        else:
            stage, filename = name.split("-", 1)
        raw = read(args.stages / stage / filename)
        artifacts[name] = raw
        if filename == "Dispatch.json":
            dispatch = json.loads(raw)
            dispatch_pins[stage] = {
                "task_sha256": dispatch["task_sha256"],
                "invocation_sha256": dispatch["invocation_sha256"],
            }
            observed_executables.add(dispatch["fusion_executable_sha256"])
        if filename == "NativeStage.json":
            observed_builds.add(json.loads(raw)["application_build"])

    if observed_builds != {args.fusion_build} or observed_executables != {args.executable_sha256}:
        raise ValueError("a stage changed native build or executable")
    artifacts["Intake.json"] = json_bytes({
        "schema": "fusion-span-native-intake-v1",
        "case": args.case,
        "model_sha256": model_digest,
        "candidate_sha256": candidate_digest,
        "sdk_revision": args.sdk_revision,
        "producer_revision": packet["producer_commit"],
        "application_build": args.fusion_build,
        "executable_sha256": args.executable_sha256,
        "probes": row["independent_matching_control"]["probes"],
        "dispatch": dispatch_pins,
    })
    receipt = json_bytes({
        "schema": "fusion-span-native-proof-v1",
        "model_sha256": model_digest,
        "candidate_sha256": candidate_digest,
        "artifacts": {name: digest(raw) for name, raw in artifacts.items()},
    })
    args.output.mkdir()
    evidence = args.output / "Evidence"
    evidence.mkdir()
    for name, raw in artifacts.items():
        (evidence / name).write_bytes(raw)
    (args.output / "Receipt.json").write_bytes(receipt)
    return {
        "case": args.case,
        "source_sha256": digest(source),
        "source_model_sha256": model_digest,
        "candidate_sha256": candidate_digest,
        "receipt_sha256": digest(receipt),
        "kit_sdk_revision": args.sdk_revision,
        "producer_revision": packet["producer_commit"],
        "original_native_intake_sha256": args.intake_sha256,
        "qualification": "unverified",
    }


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("sdk", "intake", "stages", "output"):
        parser.add_argument("--" + name, type=lambda value: Path(value).resolve(), required=True)
    for name in ("sdk-revision", "intake-sha256", "case", "fusion-build", "executable-sha256"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    select_runtime(args.sdk, args.sdk_revision)
    print(json_bytes(package(args)).decode("utf-8"), end="")
