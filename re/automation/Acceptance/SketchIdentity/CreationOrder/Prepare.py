import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[3]))
from Acceptance.SketchIdentity.CreationOrder.Contract import KKind, KRule, check_request, planned_sequence
from Acceptance.SketchIdentity.Prepare import write
from InferenceGrid.Authoring.SolidSources import ReadSolidPins
from Records import specification, digest


def main():
    parser = argparse.ArgumentParser(description="Prepare a separately registered creation-order pair; never launch native code")
    parser.add_argument("--revision", required=True)
    parser.add_argument("--resource", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--reverse-second", action="store_true")
    args = parser.parse_args()
    if args.resource != "application:solidworks:catalogue":
        raise ValueError("existing shared SOLIDWORKS resource required")
    root = Path(__file__).resolve().parents[5]
    output = args.output.resolve()
    if output.exists() or output.is_relative_to(root):
        raise ValueError("unused output outside checkout required")
    pins = ReadSolidPins(args.revision, root)
    request = check_request({"schema": "kit-sketch-creation-order-request/1", "role": "authoring-control", "recipe": "P03CreationOrder", "reverse_second": args.reverse_second})
    registration = Path(__file__).with_name("Registration.json")
    name = "SketchCreationOrder:request:" + digest(request)
    job = specification({"id": "SketchCreationOrder:" + digest([args.revision, request]), "kind": KKind, "rule_version": KRule,
        "tool_version": args.revision, "inputs": {"request": name}, "resources": [args.resource],
        "options": {"request_sha256": digest(request), "registration_sha256": hashlib.sha256(registration.read_bytes()).hexdigest()},
        "max_attempts": 1, "timeout_seconds": 900, "lease_seconds": 60})
    output.mkdir(parents=True, mode=0o700)
    write(output / "Request.json", request)
    write(output / "Job.json", job)
    write(output / "Bindings.json", {"bindings": [{"name": name, "file": str(output / "Request.json")}]})
    write(output / "SourceReceipt.json", {"source_revision": args.revision, "source_pins": pins,
        "registration_sha256": job["options"]["registration_sha256"], "request_sha256": digest(request), "native_executed": False,
        "planned_sequences": [planned_sequence(False, False), planned_sequence(True, args.reverse_second)],
        "identity_basis": "planned labels and coordinates are not measured native identity"})
    print(json.dumps({"prepared": True, "samples": 2, "native_executed": False}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"error_class": type(error).__name__}), file=sys.stderr)
        sys.exit(1)
