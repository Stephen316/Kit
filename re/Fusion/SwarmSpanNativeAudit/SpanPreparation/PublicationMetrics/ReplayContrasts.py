"""Replay public Fusion publication refusals with exact raw custody and rebound metric contradictions."""

import argparse
from hashlib import sha256
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ReadResiduals import residuals


OLD_REVISION = "fae2634aef30bc3c62966732256df93577c7f6c2"
CONTROL_REFUSALS = {
    "PaletteCyanDiscovery": "exact native body bounds",
    "PaletteRedHoldout": "native material label",
}
STAGE = "ControlBefore"
PHASE = "authored"
CONTRASTS = {
    "Original": None,
    "VolumeAndMass": "model cylinder volume",
    "Area": "model cylinder area",
    "Mass": "model body mass",
    "Density": "model body density",
    "Center": "model center of mass",
    "MassClosure": "body mass contradicts measured volume and density",
    "MassCohort": "model body mass",
}


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def checked(path, expected):
    raw = path.read_bytes()
    if digest(raw) != expected:
        raise ValueError(f"{path.name} disagrees with its frozen SHA-256")
    return raw


def bind_contrast(original, receipt_bytes, contrast):
    if contrast == "Original":
        return original, receipt_bytes
    changed = {}
    stages = (
        tuple(name.removesuffix("-NativeStage.json") for name in original if name.endswith("-NativeStage.json"))
        if contrast == "MassCohort" else (STAGE,)
    )
    for scope in stages:
        stage_name = f"{scope}-NativeStage.json"
        transport_name = f"{scope}-Transport.json"
        stage = json.loads(original[stage_name])
        transfer = json.loads(original[transport_name])
        phases = stage["observations"] if contrast == "MassCohort" else (PHASE,)
        for phase in phases:
            body, = stage["observations"][phase]["bodies"]
            mutate_body(body, contrast)
        stage_bytes = canonical(stage)
        row, = (value for value in transfer["artifacts"] if value["name"] == "NativeStage.json")
        row.update(size=len(stage_bytes), sha256=digest(stage_bytes))
        transfer["stage_sha256"] = row["sha256"]
        changed[stage_name] = stage_bytes
        changed[transport_name] = canonical(transfer)
    receipt = json.loads(receipt_bytes)
    receipt["artifacts"].update({name: digest(raw) for name, raw in changed.items()})
    result = {**original, **changed}
    assert set(name for name, raw in result.items() if raw != original[name]) == set(changed)
    return result, canonical(receipt)


def mutate_body(body, contrast):
    if contrast == "Center":
        center = body["center_cm"]
        width = body["max_cm"][0] - body["min_cm"][0]
        center[0] += width / 8
        assert body["min_cm"][0] < center[0] < body["max_cm"][0]
    elif contrast == "MassClosure":
        body["volume_cm3"] *= 1 + 7.5e-9
        body["mass_kg"] *= 1 - 7.5e-9
    else:
        keys = {
            "VolumeAndMass": ("volume_cm3", "mass_kg"),
            "Area": ("area_cm2",),
            "Mass": ("mass_kg",),
            "MassCohort": ("mass_kg",),
            "Density": ("density_kg_per_cm3",),
        }
        for key in keys[contrast]:
            body[key] *= 2


def load_inputs(args):
    receipt = checked(args.packet / "Receipt.json", args.receipt_sha256)
    manifest = json.loads(receipt)
    directory = args.packet / "Evidence"
    if any(Path(name).name != name or name in (".", "..") for name in manifest["artifacts"]):
        raise ValueError("the original packet evidence uses an invalid basename")
    original = {
        name: checked(directory / name, expected)
        for name, expected in manifest["artifacts"].items()
    }
    if {path.name for path in directory.iterdir()} != set(original):
        raise ValueError("the original packet evidence inventory differs")
    candidate = checked(args.candidate, manifest["candidate_sha256"])
    source = checked(args.source, args.source_sha256)
    return receipt, original, source, candidate


def snapshot(folder):
    return {path.relative_to(folder): path.read_bytes() for path in folder.rglob("*") if path.is_file()}


def run_sdk(runtime, folder, model, candidate, receipt, artifacts, output):
    from convert.adapters.Fusion import PublishSpan, SpanCandidate
    from interchange import CadDocument

    try:
        PublishSpan(
            CadDocument.from_json(model.decode()), SpanCandidate(candidate), receipt, artifacts, output,
        )
    except (ValueError, FileExistsError) as error:
        return type(error).__name__, str(error)
    raise AssertionError(f"unqualified proof returned a result from {runtime} in {folder.name}")


def run_cli(sdk, folder, output):
    env = {
        **os.environ,
        "PYTHONPATH": os.pathsep.join((str(sdk / "src"), str(sdk / "Cli"))),
        "PYTHONDONTWRITEBYTECODE": "1",
    }
    command = [
        sys.executable, "-BP", "-m", "KitCli", "publish-fusion",
        "Source.json", "Candidate.f3d", "Receipt.json", output.name, "--evidence", "Evidence",
    ]
    result = subprocess.run(command, cwd=folder, env=env, capture_output=True, text=True, timeout=90)
    if result.returncode != 1 or result.stdout:
        raise AssertionError(f"unexpected CLI outcome: {result.returncode} {result.stdout} {result.stderr}")
    detail = json.loads(result.stderr)
    return detail["error"], detail["message"]


def replay(args):
    runtime = subprocess.check_output(["git", "-C", str(args.sdk), "rev-parse", "HEAD"], text=True).strip()
    if runtime != args.sdk_revision:
        raise ValueError("SDK revision differs")
    tracked_dirty = subprocess.check_output(
        ["git", "-C", str(args.sdk), "status", "--porcelain", "--", "src", "Cli"], text=True,
    )
    changed = dict(value.split("=", 1) for value in args.changed_source)
    if {line[3:] for line in tracked_dirty.splitlines()} != set(changed):
        raise ValueError("SDK source or CLI changes differ from the explicit pins")
    for path, expected in changed.items():
        checked(args.sdk / path, expected)
    sys.path.insert(0, str(args.sdk / "src"))
    import convert

    assert Path(convert.__file__).resolve().is_relative_to(args.sdk / "src")
    receipt, original, source, candidate = load_inputs(args)
    case = json.loads(original["Intake.json"])["case"]
    control_refusal = CONTROL_REFUSALS[case]
    args.output.mkdir()
    results = {}
    for contrast in args.contrasts:
        evidence, manifest = bind_contrast(original, receipt, contrast)
        folder = args.output / contrast
        evidence_dir = folder / "Evidence"
        evidence_dir.mkdir(parents=True)
        for name, raw in evidence.items():
            (evidence_dir / name).write_bytes(raw)
        (folder / "Source.json").write_bytes(source)
        (folder / "Candidate.f3d").write_bytes(candidate)
        (folder / "Receipt.json").write_bytes(manifest)
        absent = folder / "Absent.f3d"
        occupied = folder / "Occupied.f3d"
        occupied.write_bytes(b"existing destination")
        original_files = snapshot(folder)
        expected = (
            control_refusal
            if (runtime == OLD_REVISION and not changed) or case == "PaletteCyanDiscovery" or contrast == "Original"
            else CONTRASTS[contrast]
        )
        results[contrast] = {"receipt_sha256": digest(manifest), "outcomes": {}}
        for boundary, target in product(args.boundaries, (absent, occupied)):
            if boundary == "sdk":
                error, diagnostic = run_sdk(runtime, folder, source, candidate, manifest, evidence, target)
            else:
                error, diagnostic = run_cli(args.sdk, folder, target)
            if target == absent:
                assert error == "ValueError" and expected in diagnostic, (contrast, boundary, diagnostic)
            else:
                assert error == "FileExistsError", (contrast, boundary, diagnostic)
            assert snapshot(folder) == original_files
            results[contrast]["outcomes"][f"{boundary} {target.stem}"] = diagnostic if target == absent else error
    assert load_inputs(args) == (receipt, original, source, candidate)
    for path, expected in changed.items():
        checked(args.sdk / path, expected)
    return {
        "case": case, "sdk_revision": runtime, "sdk_changed_source_sha256": changed,
        "original_receipt_sha256": digest(receipt),
        "source_sha256": digest(source), "candidate_sha256": digest(candidate),
        "adversarial_transport_only": True, "native_qualification_asserted": False, "cases": results,
        "original_analytic_residuals": residuals(source, original),
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("sdk", "packet", "source", "candidate", "output"):
        parser.add_argument("--" + name, type=lambda value: Path(value).resolve(), required=True)
    for name in ("sdk-revision", "receipt-sha256", "source-sha256"):
        parser.add_argument("--" + name, required=True)
    parser.add_argument("--changed-source", action="append", default=[], metavar="REPO_PATH=SHA256")
    parser.add_argument("--boundaries", nargs="+", choices=("sdk", "cli"), default=("sdk", "cli"))
    parser.add_argument("--contrasts", nargs="+", choices=tuple(CONTRASTS), default=tuple(CONTRASTS))
    args = parser.parse_args()
    output = canonical(replay(args))
    (args.output / "Results.json").write_bytes(output)
    sys.stdout.buffer.write(output)
