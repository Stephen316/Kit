"""Run the frozen source-free writer against discovery, held-out and refused cases."""

import argparse
from dataclasses import asdict, replace
from hashlib import sha256
import json
from pathlib import Path
import platform
import subprocess
import sys
import traceback

from convert import open_document
from Generate import Request, generate
from Verify import altered_archive, verify


def digest(payload):
    return sha256(payload).hexdigest()


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def git(checkout, *cmd):
    return subprocess.check_output(["git", *cmd], cwd=checkout).decode().strip()


def audit_reads(checkout):
    active = [False]
    resources = set()
    blocked = {".f3d", ".f3z", ".smb", ".asm", ".dat", ".xz", ".zip"}
    catalogue = checkout / "src/convert/Formats/Fusion/EntityCodec/Vocabulary/NativeClasses.xz"

    def sensor(event, args):
        if not active[0] or event != "open" or isinstance(args[0], int):
            return
        path = Path(args[0]).resolve()
        if path.suffix.lower() in blocked and path != catalogue:
            raise ValueError(f"Native or captured input was requested: {path.name}")
        if path.suffix.lower() in {".py", ".pyc", ".pyd", ".dll"}:
            return
        if not path.is_relative_to(checkout / "src"):
            raise ValueError(f"Source-free construction attempted an unqualified resource: {path.name}")
        resources.add(path.relative_to(checkout).as_posix())

    sys.addaudithook(sensor)
    return active, resources


def required_refusal(call, expected):
    try:
        call()
    except ValueError as error:
        if expected not in str(error):
            raise
        return str(error)
    raise RuntimeError("Counterexample unexpectedly accepted")


def generate_case(request, destination, audit):
    audit[0] = True
    try:
        candidate = generate(request)
    finally:
        audit[0] = False
    report = verify(candidate, request)
    expected = {
        True: "saved geometry or parameter values disagree",
        False: "label identifies another physical station",
    }
    refusals = {}
    for wrong_journal, reason in expected.items():
        broken = altered_archive(candidate, altered_journal=wrong_journal)
        name = "WrongLiveCap" if wrong_journal else "WrongSavedRim"
        refusals[name] = {
            "sha256": digest(broken),
            "reason": required_refusal(lambda: open_document(broken), reason),
        }
        (destination / f"{name}.f3d").write_bytes(broken)
    (destination / "Request.json").write_bytes(json_bytes(asdict(request)))
    (destination / "Candidate.f3d").write_bytes(candidate)
    document = open_document(candidate)
    (destination / "NeutralDocument.json").write_bytes((document.to_json() + "\n").encode())
    return {
        **report,
        "candidate_sha256": digest(candidate),
        "bytes": len(candidate),
        "derived_refusals": refusals,
        "artifacts": {
            path.name: digest(path.read_bytes()) for path in sorted(destination.iterdir())
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sdk_checkout", type=Path)
    parser.add_argument("unused_output", type=Path)
    args = parser.parse_args()
    checkout = args.sdk_checkout.resolve()
    out = args.unused_output.resolve()
    if git(checkout, "status", "--porcelain", "--", "src/convert", "src/interchange"):
        raise ValueError("Pristine SDK checkout is required")
    out.mkdir(parents=True)
    audit, resources = audit_reads(checkout)
    sources = ("Generate.py", "Snapshot.py", "Verify.py", "RunLadder.py")
    report = {
        "sdk_revision": git(checkout, "rev-parse", "HEAD"),
        "generator": {
            name: digest(Path(__file__).with_name(name).read_bytes().replace(b"\r\n", b"\n"))
            for name in sources
        },
        "python": platform.python_version(),
        "python_executable_sha256": digest(Path(sys.executable).read_bytes()),
        "native_application_ran": False,
        "vendor_loadable": False,
        "application_usable": False,
        "rows": [],
    }
    cases = (
        ("Centered", "discovery", (0, 0, 7.25, 30, 11)),
        ("Translated", "discovery", (11, -4, 5, 21, 13)),
        ("ShortAlong", "held_out", (-12.625, 19.375, 4.875, 0.75, 96.125)),
        ("LongAlong", "held_out", (27.125, -13.625, 18.875, 93.375, 2.125)),
        ("TinyCircle", "held_out", (-0.625, -21.125, 1.375, 2.75, 4.625)),
        ("BothShifted", "held_out", (30.875, 22.625, 9.125, 44.875, 44.125)),
    )
    for name, cohort, values in cases:
        row = {"case": name, "cohort": cohort, "inputs_mm": values}
        case = out / name
        case.mkdir()
        try:
            row.update(generate_case(Request(name, *values), case, audit))
            row["status"] = "passed"
        except Exception:
            row["status"] = "failed"
            (case / "Failure.txt").write_text(traceback.format_exc(), encoding="utf-8")
        report["rows"].append(row)
        print(name, row["status"], flush=True)
        (out / "Receipt.json").write_bytes(json_bytes(report))
    good = Request("Input refusal", 2, 4, 6, 8, 10)
    report["input_refusals"] = {
        name: required_refusal(lambda: replace(good, **field), reason)
        for name, field, reason in (
            ("boolean_center", {"x_mm": True}, "finite millimeter"),
            ("nonfinite_center", {"y_mm": float("inf")}, "finite millimeter"),
            ("zero_radius", {"radius_mm": 0.0}, "must be positive"),
            ("negative_against", {"against_mm": -10.0}, "must be positive"),
            ("equal_distances", {"against_mm": 8}, "unequal TwoSides"),
        )
    }
    report["constructor_resources"] = {
        name: digest((checkout / name).read_bytes()) for name in sorted(resources)
    }
    (out / "Receipt.json").write_bytes(json_bytes(report))
    return int(any(row["status"] != "passed" for row in report["rows"]))


if __name__ == "__main__":
    raise SystemExit(main())
