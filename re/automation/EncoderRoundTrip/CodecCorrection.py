import argparse
import hashlib
import json
import subprocess
from pathlib import Path
import sys

sys.path[:0] = [str(Path(__file__).resolve().parents[1]), str(Path(__file__).resolve().parents[3] / "src")]

from CodecPatch import produce, revision
from InferenceInputs import parse_metadata, read_file
from Sessions import write_private


def repair_failed_round_trip(root, output, result, plan_path, *, input_directory=None):
    if result.get("status") not in {"failed", "incomplete"}:
        return {"status": "not_needed"}
    raw = read_file(plan_path, 128 * 1024)
    plan = parse_metadata(raw)
    if not isinstance(plan, dict) or set(plan) - {"deployment"} != {"schema", "base", "repairs"} or plan["schema"] != 1:
        raise ValueError("invalid round trip correction plan")
    if plan["base"] != revision():
        raise ValueError("round trip correction requires the approved source revision")
    entries = plan["repairs"]
    if not isinstance(entries, list) or not 1 <= len(entries) <= 2:
        raise ValueError("authorize one or two evidence bound codec repairs")
    modes = set()
    prepared = []
    for entry in entries:
        common = {"request", "request_sha256", "image"}
        if not isinstance(entry, dict) or set(entry) not in (common | {"store", "job", "receipt"}, common | {"inference_feature"}):
            raise ValueError("invalid codec repair authorization")
        request = Path(entry["request"])
        store = Path(entry["store"]) if "store" in entry else None
        if not request.is_absolute() or store is not None and not store.is_absolute():
            raise ValueError("codec correction requires absolute request and store paths")
        request_bytes = read_file(request, 128 * 1024)
        if hashlib.sha256(request_bytes).hexdigest() != entry["request_sha256"]:
            raise ValueError("codec repair request differs from its authorization")
        spec = parse_metadata(request_bytes)
        mode = spec["contract"]["mode"]
        if mode not in {"reader", "writer"} or mode in modes or spec["base"] != plan["base"]:
            raise ValueError("authorize each reader or writer mode once at the approved revision")
        modes.add(mode)
        prepared.append((entry, request_bytes, mode))
    if Path(output).resolve().is_relative_to(Path(root).resolve()):
        raise ValueError("codec correction output must stay outside the source checkout")
    directory = Path(output).resolve() / "CodecCorrection"
    directory.mkdir(mode=0o700, parents=True, exist_ok=False)
    failure = directory / "Failure.json"
    write_private(failure, result)
    source_sha256 = result.get("source_sha256")
    corpus = Path(output if input_directory is None else input_directory).resolve() / "Corpus.json"
    if source_sha256 is None and corpus.is_file():
        captured = parse_metadata(read_file(corpus, 4 * 1024 * 1024))
        (asset,) = captured["assets"]
        source_sha256 = asset["sha256"]
    state = {
        "schema": 1,
        "base": plan["base"],
        "original_input_sha256": source_sha256,
        "plan_sha256": hashlib.sha256(raw).hexdigest(),
        "failure_sha256": hashlib.sha256(failure.read_bytes()).hexdigest(),
        "status": "running",
        "repairs": [],
        "native_acceptance": "not_established",
        "portable_complete": False,
    }
    write_private(directory / "Result.json", state)
    for entry, request_bytes, mode in prepared:
        request = directory / (mode + "-request.json")
        request.write_bytes(request_bytes)
        try:
            if "inference_feature" in entry:
                from EncoderRoundTrip.FailureInference import infer_failure

                inferred = infer_failure(Path(root), directory / (mode + "-inference"),
                                         parse_metadata(request_bytes)["scope"], entry["inference_feature"], failure)
                entry = {**entry, **{key: inferred[key] for key in ("store", "job", "receipt")}}
            outcome = produce(argparse.Namespace(
                request=request,
                image=entry["image"],
                candidate=None,
                output=directory / (mode + ".patch"),
                store=Path(entry["store"]),
                job=entry["job"],
                receipt=entry["receipt"],
                failure_report=failure,
            ))
            state["repairs"].append({"mode": mode, "status": "offline_candidate", **outcome})
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, SyntaxError, subprocess.SubprocessError) as error:
            state["repairs"].append({"mode": mode, "status": "blocked", "reason": str(error)[:2048]})
        write_private(directory / "Result.json", state)
    state["status"] = "awaiting_native_acceptance" if all(
        item["status"] == "offline_candidate" for item in state["repairs"]
    ) else "blocked"
    if state["status"] == "awaiting_native_acceptance" and "deployment" in plan:
        from EncoderRoundTrip.CandidateDeployment import deploy_candidate

        try:
            deployment = deploy_candidate(root, directory, state, plan["deployment"])
            state["deployment"] = deployment
            if deployment["status"] == "accepted":
                state["status"] = "completed"
                state["native_acceptance"] = "established"
        except (OSError, ValueError, RuntimeError, KeyError, TypeError, subprocess.SubprocessError) as error:
            state["status"] = "blocked"
            state["deployment_error"] = str(error)[:2048]
    write_private(directory / "Result.json", state)
    return {"status": state["status"], "report": str(directory / "Result.json"),
            "native_acceptance": state["native_acceptance"],
            "deployment": state.get("deployment")}


def main():
    parser = argparse.ArgumentParser(description="Qualify corrections for a saved failed reader writer result", allow_abbrev=False)
    parser.add_argument("--result", type=Path, required=True)
    parser.add_argument("--plan", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = parse_metadata(read_file(args.result, 4 * 1024 * 1024))
    outcome = repair_failed_round_trip(Path(__file__).resolve().parents[3], args.output, result, args.plan,
                                      input_directory=args.result.resolve().parent)
    print(json.dumps(outcome, sort_keys=True))
    return 0 if outcome["status"] == "not_needed" else 2


if __name__ == "__main__":
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError, KeyError, TypeError) as error:
        raise SystemExit("codec correction refused: " + str(error))
