import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys

from Native import native_graph
from Compare import compare

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "SketchIdentity"))
from Verify import verify


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description="Offline authenticated discovery inventory comparison; never promotes archive identities")
    parser.add_argument("--plan", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    if args.output.exists():
        raise ValueError("output already exists")
    plan = json.loads(args.plan.read_bytes())
    if plan["role"] != "discovery" or not plan["runs"]:
        raise ValueError("discovery runs required before input intake")
    report = {"schema": "kit-sketch-correlation/2", "task": "A08c-SketchIdentityCorrelation", "plan_sha256": digest(args.plan),
              "tool_sha256": {path.name: digest(path) for path in sorted(Path(__file__).parent.glob("*.py"))},
              "dependencies_sha256": {name: digest(Path(__file__).resolve().parents[1] / name) for name in ("SketchIdentity/Verify.py", "SketchIdentity/OwnerScope.py", "SketchPromotion/Source.py")},
              "runs": [], "comparisons": [], "native_to_archive_bijection": False, "portable_complete": False, "native_acceptance": "not_established"}
    observed = []
    for run in plan["runs"]:
        proof_path = Path(run["parent_proof"])
        if digest(proof_path) != run["parent_proof_sha256"]:
            raise ValueError("parent admission proof changed")
        proof = json.loads(proof_path.read_bytes())
        if proof["source_revision"] != "fe1ac390845b1b192a026cd4dcf6b73e62f410e2" or proof["source_pins"] != 305 or proof.get("original_input_hashes_unchanged", proof.get("original_inputs_unchanged", proof.get("independent_process"))) is not True:
            raise ValueError("unadmitted native source or inputs")
        output = Path(proof["native_output"])
        manifest_path = output / "SketchIdentityRequest.json"
        verified = verify(output, manifest_path)
        if verified != proof["verification"]:
            raise ValueError("parent verification does not match native artifacts")
        native = json.loads((output / "SketchIdentity.json").read_bytes())
        if native["exact_application_build"] != "34.4.1":
            raise ValueError("native api revision differs")
        manifest = json.loads(manifest_path.read_bytes())
        run_rows = []
        for sample, result in zip(manifest["samples"], native["results"], strict=True):
            if result["identity"]["schema"] == "kit-sketch-identity/3":
                raise ValueError("historical admission proof predates ordered operands")
            graph, counts = native_graph(result["identity"])
            process = subprocess.run([sys.executable, "-I", str(Path(__file__).with_name("ArchiveWorker.py"))], input=json.dumps(dict(sample, root=plan["decoder_root"], revision=plan["decoder_revision"])), capture_output=True, text=True, timeout=180, check=False)
            if process.returncode:
                raise ValueError("pinned archive observation failed")
            archive = json.loads(process.stdout)
            from Correlate import correlate
            correlation = correlate(graph, archive["sketches"])
            row = {"input_sha256": sample["sha256"], "native_counts": counts, "decoder_source": archive["source"], "neutral_sha256": archive["neutral_sha256"], "archive_comparison": correlation}
            run_rows.append(row)
            observed.append((sample["sha256"], graph))
        report["runs"].append({"parent_proof_sha256": digest(proof_path), "api_revision": native["exact_application_build"], "verification": verified, "results": run_rows})
    for left in range(len(observed)):
        for right in range(left + 1, len(observed)):
            report["comparisons"].append({"left": left, "right": right, "same_input": observed[left][0] == observed[right][0], "native_nonopaque_observations_equal": observed[left][1] == observed[right][1], "sections": compare(observed[left][1], observed[right][1]), "scope": "API observations under equal owner labels only; no cross-save or archive identity assertion"})
    if report["tool_sha256"] != {path.name: digest(path) for path in sorted(Path(__file__).parent.glob("*.py"))} or report["dependencies_sha256"] != {name: digest(Path(__file__).resolve().parents[1] / name) for name in report["dependencies_sha256"]}:
        raise ValueError("correlation sources changed during run")
    report["limitations"] = ["parent must authenticate discovery lineage; declarations and hashes alone do not authenticate a split", "native numeric operand membership is a candidate until GetSketch owner is independently identified; token bytes never supply ownership", "archive pairs are candidates without API getter to loader member authority", "region references have no native entity ID join", "parameter scalar expression flags and authored versus derived classification remain unqualified", "no heldout inference or evaluation; no native launches or model charges"]
    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8", newline="\n") as target:
        json.dump(report, target, indent=2, sort_keys=True)
        target.write("\n")
    print(json.dumps({"status": "recorded", "inventories": len(observed), "native_to_archive_bijection": False}))


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        print(json.dumps({"error_class": type(error).__name__}), file=sys.stderr)
        sys.exit(1)
