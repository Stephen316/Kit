import difflib
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from CatalogueReplay import json_bytes, pinned_file, sha256
from CodecPatch import git, snapshot
from CodecPromotion.Candidate import propose, replacements
from CodexAdvice.AdviceOptions import AdviceOptions
from CodexAdvice.ProviderEnv import provider_env
from GapRepair.Run import qualification_image, reserve_profile
from InferenceInputs import parse_metadata, read_file
from Sessions import write_private
from Supervisor import lock
from EncoderRoundTrip.ToolingCheck import run_probe


MODULE = "re/automation/InferenceGrid/Authoring/NativeReport.py"


def repair_tooling(root, source, digest, store, profile, state, native_base, stop, *, reader=None, guard=None):
    report = parse_metadata(pinned_file(source, digest))
    if not report.get("supervisor_failures"):
        return None
    if any(failure != {"stage": "Authoring", "reason": "resident reader lifetime failed; inspect SolidworksReaderSession.json"}
           for failure in report["supervisor_failures"]):
        return {"status": "blocked", "reason": "outside_reader_tooling_scope"}
    if reader is not None:
        reader = parse_metadata(pinned_file(Path(reader["path"]), reader["sha256"], 1024 * 1024))
    elif source.name == "CatalogueResult.json":
        reader = parse_metadata(read_file(store.parent / "SolidworksReaderSession.json", 1024 * 1024))
    else:
        return {"status": "blocked", "reason": "missing_pinned_reader_sidecar"}
    if (reader.get("returncode") != 0 or reader.get("status") != "ready"
            or "memory_failure" not in reader or reader["memory_failure"] is not None
            or "cancelled" not in reader or reader["cancelled"] is not None or not reader.get("failures")):
        return {"status": "blocked", "reason": "reader_infrastructure_or_cancellation"}
    if not isinstance(reader["failures"], list) or any(
        reason != "inference metadata exceeds its structural limit" for reason in reader["failures"]
    ):
        return {"status": "blocked", "reason": "outside_native_report_failure_scope"}
    state.mkdir(parents=True, exist_ok=True)
    owners = state / "ScopeOwners"
    owners.mkdir(mode=0o700, exist_ok=True)
    descriptor = lock(owners / ("Tooling-" + sha256(json_bytes([native_base, digest])) + ".lock"))
    try:
        if guard is not None:
            guard()
        return repair_locked(root, source, digest, store, profile, state, native_base, stop)
    finally:
        os.close(descriptor)


def repair_locked(root, source, digest, store, profile, state, native_base, stop):
    from EncoderRoundTrip.CatalogueProgramme import revision

    base = revision(root)
    scope = state / sha256(json_bytes([native_base, {key: value for key, value in profile.items() if key != "max_calls"}]))
    scope.mkdir(exist_ok=True)
    folder = scope / ("Tooling-" + sha256(json_bytes([base, digest])))
    folder.mkdir(exist_ok=True)
    output = folder / "Result.json"
    if output.exists():
        saved = parse_metadata(read_file(output, 65536))
        if saved["status"] != "recovered_offline":
            return saved
    if stop():
        raise InterruptedError("tooling repair paused")
    image, error = qualification_image(root, base, profile["image"], folder)
    if error:
        return {"status": "blocked", "reason": error["status"]}
    original = git(root, "cat-file", "blob", f"{base}:{MODULE}", stdout=subprocess.PIPE).stdout.decode("utf-8")
    with TemporaryDirectory(prefix="kit-tooling-") as temporary:
        tree = Path(temporary) / "Tree"
        tree.mkdir()
        snapshot(tree, base)
        paths = git(root, "ls-tree", "-r", "--name-only", base, "--", "re/automation", stdout=subprocess.PIPE).stdout.decode().splitlines()
        python_paths = [path for path in paths if path.endswith(".py")]
        batch = git(root, "cat-file", "--batch", input="".join(f"{base}:{path}\n" for path in python_paths).encode(),
                    stdout=subprocess.PIPE).stdout
        offset = 0
        for path in python_paths:
            end = batch.index(b"\n", offset)
            header = batch[offset:end].split()
            if len(header) != 3 or header[1] != b"blob":
                raise ValueError("tooling snapshot requires tracked source blobs")
            size = int(header[2])
            target = tree / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(batch[end + 1:end + 1 + size])
            offset = end + size + 2
        baseline = run_probe(root, tree, source, digest, store, image, folder / "Baseline", stop)
        write_private(folder / "Baseline.json", baseline)
        result = {"schema": 1, "catalogue_sha256": digest, "controller_revision": base,
                  "native_revision": native_base, "replay_sdk_revision": base, "native_acceptance": "not_established",
                  "host_sources_changed": False, "status": "recovered_offline"}
        if baseline["status"] != "passed":
            if not baseline.get("parser_failed"):
                return {**result, "status": "blocked", "reason": "tooling_runtime_unavailable"}
            request = folder / "Request.json"
            response = folder / "Proposal.json"
            calls = sum(1 for pattern in ("*/Request.json", "*/Retry-*/Request.json") for _ in scope.glob(pattern))
            if request.exists() and not response.exists():
                return {**result, "status": "blocked", "reason": "interrupted_tooling_request"}
            if not response.exists():
                if stop():
                    raise InterruptedError("tooling repair paused before model request")
                finding = {"kind": "research_reader_tooling_failure", "catalogue_sha256": digest,
                           "failure_class": baseline["failure_class"], "diagnostic_sha256": baseline["diagnostic_sha256"],
                           "frames": baseline.get("frames", [])}
                reserved = reserve_profile(state, scope, request,
                    {"base": base, "native_base": native_base, "max_calls": profile["max_calls"],
                     "modules": [MODULE], "finding": finding}, profile["max_calls"], stop)
                if reserved is None:
                    return {**result, "status": "blocked", "reason": "call_budget_exhausted"}
                try:
                    answer = propose(finding,
                        "Repair only native report parsing. All pinned reports must remain semantically identical. "
                        "The unchanged trusted harness rejects guard regressions and replays all retained cases. "
                        "Do not raise limits or discard evidence. No private files or paths are supplied.",
                        {MODULE: original}, purpose="tooling",
                        environment=provider_env(AdviceOptions("codex", "login", "gpt-6.2-sol", 1)))
                    proposal = {"status": "needs_evidence"} if answer == {MODULE: original} else {
                        "status": "candidate", "sources": replacements(answer, {MODULE: original})}
                except (OSError, ValueError, SyntaxError, subprocess.SubprocessError):
                    proposal = {"status": "provider_failed"}
                write_private(response, proposal)
            proposal = parse_metadata(read_file(response, 512 * 1024))
            if proposal["status"] != "candidate":
                result["status"] = proposal["status"]
            else:
                sources = replacements(proposal["sources"], {MODULE: original})
                patch = "".join(difflib.unified_diff(original.splitlines(True), sources[MODULE].splitlines(True),
                              fromfile="a/" + MODULE, tofile="b/" + MODULE))
                (folder / "Candidate.patch").write_text(patch, encoding="utf-8")
                (tree / MODULE).write_text(sources[MODULE], encoding="utf-8")
                verified = run_probe(root, tree, source, digest, store, image, folder / "Candidate", stop)
                write_private(folder / "Candidate.json", verified)
                if verified["status"] != "passed" and not verified.get("parser_failed"):
                    return {**result, "status": "blocked", "reason": "candidate_runtime_unavailable"}
                result["status"] = "recovered_offline" if verified["status"] == "passed" else "refuted"
                result["candidate_sha256"] = sha256(sources[MODULE].encode())
        result["reserved_calls"] = sum(1 for pattern in ("*/Request.json", "*/Retry-*/Request.json") for _ in scope.glob(pattern))
        if result["status"] == "recovered_offline":
            result["replay"] = str(folder / ("Candidate" if "candidate_sha256" in result else "Baseline") / "Replay.json")
        write_private(output, result)
        return result


def main():
    import argparse
    from GapRepair.Run import read_profile

    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--catalogue", type=Path, required=True)
    parser.add_argument("--sha256", required=True)
    parser.add_argument("--store", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--state", type=Path, required=True)
    parser.add_argument("--native-base", required=True)
    args = parser.parse_args()
    if args.root.resolve() != ROOT:
        parser.error("root must identify this tooling repair checkout")
    result = repair_tooling(args.root.resolve(), args.catalogue.resolve(), args.sha256,
                           args.store.resolve(), read_profile(args.profile), args.state.resolve(),
                           args.native_base, lambda: False)
    print(json.dumps(result, sort_keys=True))
    return 0 if result and result["status"] == "recovered_offline" else 2


if __name__ == "__main__":
    raise SystemExit(main())
