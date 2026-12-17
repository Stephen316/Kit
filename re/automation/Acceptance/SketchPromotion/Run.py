import argparse
import hashlib
import json
import subprocess
import sys
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description="Offline discovery-only sketch promotion diagnostic; never qualifies CAD semantics")
    parser.add_argument("--root", required=True, type=Path)
    parser.add_argument("--revision", required=True)
    parser.add_argument("--manifest", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    manifest_raw = args.manifest.read_bytes()
    manifest = json.loads(manifest_raw)
    receipt = manifest.get("split_receipt_sha256")
    if manifest.get("role") != "discovery" or not isinstance(receipt, str) or len(receipt) != 64 or any(char not in "0123456789abcdef" for char in receipt):
        raise ValueError("discovery declaration and split receipt hash required")
    samples = manifest["samples"]
    if not samples or any(sample.get("role") != "discovery" for sample in samples):
        raise ValueError("every sample must be declared discovery before intake")
    if args.output.exists():
        raise ValueError("output must be unused")
    results = []
    for sample in samples:
        request = dict(sample, root=str(args.root.resolve()), revision=args.revision)
        runs = []
        for repeat in range(2):
            process = subprocess.run(
                [sys.executable, "-I", str(Path(__file__).with_name("Worker.py"))],
                input=json.dumps(request), capture_output=True, text=True, timeout=180, check=False,
            )
            if process.returncode:
                raise RuntimeError("decoder diagnostic process failed")
            runs.append(json.loads(process.stdout))
        if runs[0] != runs[1]:
            raise ValueError("independent decoder processes disagree")
        results.append(runs[0])
    report = {
        "schema": 1, "task": "A08c-SketchPromotion", "role": "discovery",
        "manifest_sha256": hashlib.sha256(manifest_raw).hexdigest(),
        "split_receipt_sha256": manifest["split_receipt_sha256"],
        "tool_sha256": {path.name: hashlib.sha256(path.read_bytes()).hexdigest() for path in sorted(Path(__file__).parent.glob("*.py"))},
        "repeat_processes": 2, "results": results,
        "portable_complete": False, "native_acceptance": "not_established",
        "limitations": ["caller declaration does not authenticate split eligibility", "inventory does not establish semantic or reference identity", "no heldout evaluation or native acceptance"],
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as target:
        json.dump(report, target, indent=2, sort_keys=True)
        target.write("\n")
    print(json.dumps({"diagnostic": "recorded", "samples": len(results), "portable_complete": False}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"diagnostic_error": type(error).__name__}), file=sys.stderr)
        sys.exit(1)
