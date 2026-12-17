import argparse
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from Acceptance.SketchIdentity.Contract import KKind, KRule, check_request
from InferenceGrid.Authoring.SolidSources import ReadSolidPins
from Records import specification, digest


def write(path, value):
    with path.open("x", encoding="utf-8") as target:
        json.dump(value, target, indent=2, sort_keys=True, allow_nan=False)
        target.write("\n")


def main():
    parser = argparse.ArgumentParser(description="Prepare a registered retained SketchIdentity job; never launch CAD or modify a controller")
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--resource", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[4]
    raw = args.manifest.read_bytes()
    discovery = json.loads(raw)
    request = {"schema": "kit-sketch-identity-request/1", "role": discovery["role"], "split_receipt_sha256": discovery["split_receipt_sha256"],
        "samples": [{"role": sample["role"], "recipe": sample["recipe"], "input": "native." + str(index), "sha256": sample["sha256"]} for index, sample in enumerate(discovery["samples"])]}
    check_request(request)
    output = args.output.resolve()
    if output.exists() or output.is_relative_to(root):
        raise ValueError("unused output outside checkout required")
    pins = ReadSolidPins(args.revision, root)
    bindings = {}
    inputs = {}
    for sample, selected in zip(discovery["samples"], request["samples"], strict=True):
        path = Path(sample["path"])
        if not path.is_absolute() or path.suffix.lower() != ".sldprt" or path.is_symlink() or path.resolve(strict=True) != path or path.stat().st_size > 64 * 1024 * 1024:
            raise ValueError("regular absolute retained part required")
        if hashlib.sha256(path.read_bytes()).hexdigest() != selected["sha256"]:
            raise ValueError("retained discovery bytes differ")
        name = "SketchIdentity:" + selected["sha256"]
        bindings[name] = {"name": name, "file": str(path)}
        inputs[selected["input"]] = name
    name = "SketchIdentity:request:" + digest(request)
    inputs["request"] = name
    job = specification({"id": "SketchIdentity:" + digest([args.revision, request]), "kind": KKind, "rule_version": KRule,
        "tool_version": args.revision, "inputs": inputs, "resources": [args.resource], "options": {"request_sha256": digest(request), "registration_sha256": hashlib.sha256(Path(__file__).with_name("Registration.json").read_bytes()).hexdigest()},
        "max_attempts": 1, "timeout_seconds": 900, "lease_seconds": 60})
    output.mkdir(parents=True, mode=0o700)
    write(output / "Request.json", request)
    write(output / "Job.json", job)
    write(output / "Bindings.json", {"bindings": list(bindings.values()) + [{"name": name, "file": str(output / "Request.json")}]})
    write(output / "SourceReceipt.json", {"source_revision": args.revision, "source_pins": pins, "selection_manifest_sha256": hashlib.sha256(raw).hexdigest(),
        "request_sha256": digest(request), "native_executed": False, "split_authentication": "parent must authenticate retained discovery selection before controller binding"})
    print(json.dumps({"prepared": True, "samples": len(request["samples"]), "native_executed": False}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"error_class": type(error).__name__}), file=sys.stderr)
        sys.exit(1)
