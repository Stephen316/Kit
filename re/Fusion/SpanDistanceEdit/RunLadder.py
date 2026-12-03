"""Run the pinned source-to-persisted-edit-to-archive comparison ladder."""

import argparse
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
from math import isclose, pi
from pathlib import Path
import platform
import subprocess
import sys
import traceback

from EditSpan import edit, prepare, role_identity
from convert import open_document
from convert.adapters.Fusion.State.EncodeState import EncodeState
from convert.Formats.Fusion.DocumentCodec.ReadDocument import ReadDocument


MANIFEST = "re/Fusion/Reconstruction/CircularSpans/Manifest.json"


def git(root, *args):
    return subprocess.check_output(["git", *args], cwd=root)


def digest(payload):
    return sha256(payload).hexdigest()


def json_bytes(value):
    return (json.dumps(value, indent=2, sort_keys=True, allow_nan=False) + "\n").encode()


def measure_expected(sample, role, amount, literal):
    expected = deepcopy(sample["observed"])
    body = expected["bodies"][0]
    lower, upper = body["min_cm"][2], body["max_cm"][2]
    edited = amount / 10
    mode = sample["side_mode"]
    if mode == "one_sided":
        lower, upper = min(edited, 0), max(edited, 0)
    elif mode == "symmetric_full":
        lower, upper = -edited / 2, edited / 2
    elif mode == "symmetric_half":
        lower, upper = -edited, edited
    elif mode == "two_sided":
        lower, upper = (-edited, upper) if role == "against" else (lower, edited)
    else:
        raise ValueError(f"Unknown independent fixture mode {mode}")
    radius = (body["max_cm"][0] - body["min_cm"][0]) / 2
    height = upper - lower
    body["min_cm"][2] = lower
    body["max_cm"][2] = upper
    body["volume_cm3"] = pi * radius**2 * height
    body["area_cm2"] = 2 * pi * radius * (radius + height)
    body["center_cm"] = [(a + b) / 2 for a, b in zip(body["min_cm"], body["max_cm"], strict=True)]
    native_role = {"along": "AlongDistance", "against": "AgainstDistance"}[role]
    (parameter,) = (value for value in expected["parameters"] if value["role"] == native_role)
    parameter.update(value=edited, expression=literal)
    return expected


def require_measurements(document, expected):
    (body,) = document.bodies
    (native,) = expected["bodies"]
    topology = body.topology
    actual = (topology.solid_count, topology.face_count, topology.edge_count, topology.vertex_count)
    if actual != (1, native["faces"], native["edges"], native["vertices"]):
        raise ValueError("Independent analytic topology count disagrees")
    bounds = topology.bounding_box
    actual = (
        topology.volume / 1000, topology.surface_area / 100,
        *(axis / 10 for axis in (bounds.minimum.x, bounds.minimum.y, bounds.minimum.z)),
        *(axis / 10 for axis in (bounds.maximum.x, bounds.maximum.y, bounds.maximum.z)),
    )
    wanted = native["volume_cm3"], native["area_cm2"], *native["min_cm"], *native["max_cm"]
    if not all(isclose(a, b, rel_tol=1e-10, abs_tol=1e-10) for a, b in zip(actual, wanted, strict=True)):
        raise ValueError("Independent stations, bounds, area or volume disagree")


def run_case(root, revision, sample, role, amount, directory):
    payload = git(root, "show", f"{revision}:{sample['file']}")
    if digest(payload) != sample["sha256"]:
        raise ValueError("Committed source disagrees with the pinned manifest")
    source = open_document(payload)
    desired, _, _, _, literal = prepare(source, role, amount)
    requested = type(desired).from_json(desired.to_json())
    expected = measure_expected(sample, role, amount, literal)
    generated, _ = edit(payload, role, requested)
    decoded = open_document(generated)
    if replace(decoded, source=source.source) != requested:
        raise ValueError("Ordinary public SDK does not recover the complete requested graph")
    require_measurements(decoded, expected)
    files = {
        "Candidate.f3d": generated,
        "SourceDocument.json": (source.to_json() + "\n").encode(),
        "RequestedDocument.json": (requested.to_json() + "\n").encode(),
        "CandidateDocument.json": (decoded.to_json() + "\n").encode(),
        "NativeExpected.json": json_bytes(expected),
    }
    directory.mkdir()
    for name, content in files.items():
        (directory / name).write_bytes(content)
    return {
        "source_sha256": digest(payload),
        "desired_driver_id": role_identity(source.feature_timeline[-1].definition, role),
        "candidate_sha256": digest(generated),
        "candidate_bytes": len(generated),
        "typed_model_sha256": digest(json_bytes(EncodeState(ReadDocument(generated)))),
        "artifacts": {name: digest(content) for name, content in files.items()},
        "status": "generated_and_read_offline",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout", type=Path)
    parser.add_argument("unused_output", type=Path)
    parser.add_argument("source_revision")
    args = parser.parse_args()
    root = args.checkout.resolve()
    out = args.unused_output.resolve()
    revision = git(root, "rev-parse", args.source_revision).decode().strip()
    if revision != git(root, "rev-parse", "HEAD").decode().strip():
        raise ValueError("SDK and source manifest checkout revisions must match")
    if git(root, "status", "--porcelain", "--", "src/convert", "src/interchange"):
        raise ValueError("SDK and interchange source must match the pinned revision")
    raw_manifest = git(root, "show", f"{revision}:{MANIFEST}")
    samples = json.loads(raw_manifest)["samples"]
    out.mkdir(parents=True)
    frozen_code = ("EditSpan.py", "Geometry.py", "Records.py", Path(__file__).name)
    report = {
        "source_revision": revision,
        "manifest_sha256": digest(raw_manifest),
        "generator": {
            name: digest(Path(__file__).with_name(name).read_bytes().replace(b"\r\n", b"\n"))
            for name in frozen_code
        },
        "python": platform.python_version(),
        "python_executable_sha256": digest(Path(sys.executable).read_bytes()),
        "native_application_ran": False,
        "native_acceptance": False,
        "rows": [],
    }
    for sample in samples:
        if not sample["name"].startswith("Disc"):
            continue
        along = -34.75 if sample["name"] == "DiscFlip" else 34.75
        edits = [("along", along)]
        if sample["side_mode"] == "two_sided":
            edits.append(("against", 12.625))
        for role, amount in edits:
            case = f"{sample['group']}_{sample['name']}_{role}"
            directory = out / case
            row = {
                "case": case, "source": sample["file"], "role": role, "new_mm": amount,
                "mode": sample["side_mode"], "expected_source_sha256": sample["sha256"],
            }
            try:
                row.update(run_case(root, revision, sample, role, amount, directory))
            except Exception:
                directory.mkdir(exist_ok=True)
                (directory / "Failure.txt").write_text(traceback.format_exc(), encoding="utf-8")
                row["status"] = "failed"
            report["rows"].append(row)
            (out / "Receipt.json").write_bytes(json_bytes(report))
            print(case, row["status"], flush=True)
    return int(any(row["status"] == "failed" for row in report["rows"]))


if __name__ == "__main__":
    raise SystemExit(main())
