import argparse
import json
import os
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from Investigator.Storage import read, record, digest, git
from Investigator.Evidence import Evidence
from Artifacts import Artifacts
from CatalogueReplay import completed_result
from GapRepair.EvidenceRequests import export_requests
from Investigator.RepairIntake import load_requests


def command(args, env=None):
    result = subprocess.run(args, cwd=ROOT, env=env, capture_output=True, timeout=180)
    if result.returncode:
        raise RuntimeError(result.stderr.decode(errors="replace")[-1600:])
    return result.stdout


def exercise(work):
    work.mkdir(parents=True, exist_ok=True)
    capture = work / "Capture"
    command([sys.executable, str(ROOT / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py"),
             str(capture), "fresh_process", "--grouped"])
    report = read(capture / "CatalogueResult.json")
    store = Artifacts(capture / "Store", create=False)
    samples = {}
    feature = "family:extrude:boss-base-extrude"
    for identity, sample in report["samples"].items():
        job = next(item for item in sample["jobs"] if item["kind"].startswith("capture."))
        _, records = completed_result(store, job)
        samples[identity] = {"feature": feature, "case": records["case"]}
    record(capture / "AuthoringPlan.json", {"inputs_sha256": report["plan_sha256"], "samples": samples})
    descriptor = {"report": str(capture / "CatalogueResult.json"), "store": str(capture / "Store"),
        "sha256": digest((capture / "CatalogueResult.json").read_bytes()),
        "plan_sha256": digest((capture / "AuthoringPlan.json").read_bytes())}
    original = work / "Original"
    original.mkdir()
    evidence = Evidence([descriptor], original)
    evidence.failures(feature)
    key, group, _, _ = next(value for value in evidence.groups.values() if value[1]["rule"]["field"])
    scope = work / "OldRepair"
    folder = scope / key
    record(folder / "Request.json", {"rule": key, "catalogue_sha256": descriptor["sha256"], "finding": {"reason": "reader_gap"}})
    record(folder / "Proposal.json", {"status": "needs_evidence"})
    record(folder / "Group.json", group)
    module = "src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"
    profile = work / "RepairProfile.json"
    second_module = "src/convert/adapters/solidworks/Core/Records/ReadPlaneOwner.py"
    record(profile, {"image": "auto", "modules": [module, second_module], "guidance": "protocol fixture only", "max_calls": 3})
    binding = export_requests(scope, profile, capture / "CatalogueResult.json", capture / "Store", work / "Intake.json")
    binding.pop("requests")
    retry_scope = work / "RetryExport"
    retry_folder = retry_scope / key
    record(retry_folder / "Group.json", group)
    original_request = read(folder / "Request.json")
    record(retry_folder / "Request.json", original_request)
    record(retry_folder / "Proposal.json", {"status": "needs_evidence"})
    record(retry_folder / "Retry-002/Request.json", {**original_request, "attempt": 2})
    record(retry_folder / "Retry-002/Proposal.json", {"status": "needs_evidence"})
    exported = export_requests(retry_scope, profile, capture / "CatalogueResult.json", capture / "Store", work / "RetryIntake.json")
    exported.pop("requests")
    loaded = load_requests(exported)
    if len(loaded["pending"]) != 1 or "Retry-002" not in loaded["pending"][0]["request"] or len(loaded["reservations"]) != 2:
        raise RuntimeError("active retry export lost the effective proposal or earlier reservation")
    proposal = retry_folder / "Retry-002/Proposal.json"
    record(proposal, {"status": "candidate", "sources": {module: "Value = 1\n"}})
    offline = retry_folder / "Offline-fixture.json"
    record(offline, {"status": "needs_evidence", "coverage_complete": True})
    record(retry_folder / "Outcome.json", {"status": "needs_evidence", "proposal_sha256": digest(proposal.read_bytes()),
        "offline": str(offline), "offline_sha256": digest(offline.read_bytes())})
    exported = export_requests(retry_scope, profile, capture / "CatalogueResult.json", capture / "Store", work / "OfflineIntake.json")
    exported.pop("requests")
    if len(load_requests(exported)["pending"]) != 1:
        raise RuntimeError("active offline evidence need was lost")
    exported = export_requests(work / "Empty", profile, capture / "CatalogueResult.json", capture / "Store", work / "EmptyIntake.json")
    exported.pop("requests")
    if load_requests(exported)["pending"]:
        raise RuntimeError("empty evidence handoff manufactured a request")
    shared, run = work / "Shared", work / "Run"
    revision = git(ROOT, "rev-parse", "HEAD")
    spec = {"schema": 1, "directory": str(run), "shared_ledger": str(shared),
        "controller_revision": revision, "native_root": str(ROOT), "native_revision": revision,
        "host": None, "catalogues": [], "authorization": {"mode": "unlimited", "total_calls": None,
        "basis": "independently authored process protocol fixture", "approved_at": "2026-12-09T00:00:00+00:00"},
        "image": "sha256:" + "a" * 64, "model": "gpt-6.2-sol", "effort": "medium",
        "objective": "process fixture", "no_progress_limit": 3, "repairs": binding}
    config = work / "Profile.json"
    record(config, spec)
    record(run / "Pause.json", {"fixture": True})
    cli = [sys.executable, str(ROOT / "re/automation/Investigator/Command.py"), "--config", str(config)]
    command([*cli, "run"])
    scope_id = read(run / "Manifest.json")["configuration_sha256"]
    decision_root = shared / "Investigator" / scope_id
    command([*cli, "resume"])
    binary = work / "Bin"
    binary.mkdir()
    helper = binary / "Provider.py"
    helper.write_text('''import json,os,sys
from pathlib import Path
request=json.loads(sys.stdin.read().split("\\n")[-1])
assert 'service_tier="priority"' in sys.argv and 'fast_mode' in sys.argv
assert '"failures"' not in json.dumps(request["finding"])
assert len(request["finding"]["acquired_evidence"])>=2
assert any(row["action"]["tool"]=="failure_groups" for row in request["finding"]["acquired_evidence"])
sources=request["sources"]
if os.environ.get("FIXTURE_CANDIDATE")=="1":sources={path:text+"\\n" for path,text in sources.items()}
Path(sys.argv[sys.argv.index("--output-last-message")+1]).write_text(json.dumps(sources))
''')
    env = {**os.environ, "PATH": str(binary) + os.pathsep + os.environ["PATH"],
           "FIXTURE_PYTHON": sys.executable, "FIXTURE_PROVIDER": str(helper)}
    if os.name == "nt":
        shim = binary / "Provider.cs"
        shim.write_text('''using System; using System.Diagnostics;
class Provider { static int Main(string[] args) {
var info=new ProcessStartInfo(Environment.GetEnvironmentVariable("FIXTURE_PYTHON"));
info.UseShellExecute=false; info.Arguments="\\\""+Environment.GetEnvironmentVariable("FIXTURE_PROVIDER")+"\\\"";
foreach(var arg in args) info.Arguments+=" \\\""+arg.Replace("\\\"","\\\\\\\"")+"\\\"";
using(var process=Process.Start(info)){process.WaitForExit();return process.ExitCode;}
} }''')
        command([str(Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"),
                 "/nologo", "/out:" + str(binary / "codex.exe"), str(shim)])
    else:
        provider = binary / "codex"
        provider.write_text("#!" + sys.executable + "\nimport os,sys\nos.execv(os.environ['FIXTURE_PYTHON'],[os.environ['FIXTURE_PYTHON'],os.environ['FIXTURE_PROVIDER'],*sys.argv[1:]])\n")
        provider.chmod(0o755)
    number = 0

    def invoke(tool, arguments):
        nonlocal number
        number += 1
        folder = decision_root / f"Decision{number:06}"
        record(folder / "Request.json", {"charge": len(list(shared.rglob("Request.json"))) + 1})
        record(folder / "Response.json", {"reason": "process protocol fixture", "action": {"tool": tool, "arguments": arguments}})
        command([*cli, "run", "--steps", str(number)], env)
        return read(folder / "ToolResult.json")

    source = invoke("read_source", {"path": module, "start": 1, "lines": 80})
    unreplayed = invoke("repair_requests", {})
    if unreplayed["requests"][0]["required_features"] != [feature] or unreplayed["requests"][0]["replayed_gap_ids"]:
        raise RuntimeError("pending request lost its native feature ownership or manufactured a replay")
    failures = invoke("failure_groups", {"feature": feature})
    pending = invoke("repair_requests", {})
    repair_id = pending["requests"][0]["repair_id"]
    if not pending["requests"][0]["replayed_gap_ids"] or not pending["acquired_receipts"]:
        raise RuntimeError("pending request omitted its reproduced gap or retained acquisition ids")
    outside = invoke("read_source", {"path": "src/convert/adapters/solidworks/Core/Native.py", "start": 1, "lines": 1})
    wrong_source = invoke("retry_repair", {"repair_id": repair_id,
        "evidence_ids": [outside["tool_receipt"], failures["tool_receipt"]]})
    if wrong_source["status"] != "source_context_required" or module not in wrong_source["modules"]:
        raise RuntimeError("unapproved source context did not return actionable bounded guidance")
    index = run / "FailureIndex.json"
    retained_index = run / "FailureIndexBeforeSelection.json"
    index.rename(retained_index)
    absent = invoke("retry_repair", {"repair_id": repair_id,
        "evidence_ids": [source["tool_receipt"], failures["tool_receipt"], outside["tool_receipt"]]})
    retained_index.rename(index)
    if absent["status"] != "failure_replay_required" or absent["required_features"] != [feature]:
        raise RuntimeError("unreplayed request did not return its owning replay selection")
    for status in ("failed", "interrupted", "native_capture_incomplete"):
        handle = "capture-" + status
        record(run / "Native" / status / "State.json", {"handle": handle, "status": status,
            "output": str(work / (status + "Output"))})
        result = invoke("capture_status", {"capture_id": handle})
        if "tool_receipt" in result:
            raise RuntimeError("failed or zero-verified capture issued usable evidence")
    unusable = {"action": {"tool": "capture_status", "arguments": {"capture_id": "capture-zero"}},
        "result": {"status": "native_evidence_available", "native_verified_cases": 0, "native_stage": "no_verified_samples"},
        "controller_revision": revision, "intake_sha256": digest(load_requests(binding))}
    unusable_id = digest(unusable)
    record(run / "RepairEvidence/Receipts" / (unusable_id + ".json"), unusable)
    unusable_retry = invoke("retry_repair", {"repair_id": repair_id, "evidence_ids": [source["tool_receipt"], unusable_id]})
    if unusable_retry["status"] != "tool_error":
        raise RuntimeError("tool-name-only evidence reached the provider")
    extra_source = invoke("read_source", {"path": module, "start": 3, "lines": 80})
    only_sources = invoke("retry_repair", {"repair_id": repair_id,
        "evidence_ids": [source["tool_receipt"], extra_source["tool_receipt"]]})
    if only_sources["status"] != "tool_error" or list((shared / "EvidenceRetries").glob("*/Request.json")):
        raise RuntimeError("source-only request reached the provider")
    request = {"repair_id": repair_id, "evidence_ids": [source["tool_receipt"], failures["tool_receipt"]]}
    before = len(list(shared.rglob("Request.json")))
    first = invoke("retry_repair", request)
    second = invoke("retry_repair", request)
    if first["status"] != "needs_evidence" or not second["reused"]:
        raise RuntimeError("actual acquired evidence retry or duplicate suppression failed")
    if len(list(shared.rglob("Request.json"))) != before + 3:
        raise RuntimeError("retry did not charge exactly one provider reservation and two decisions")
    receipt = run / "RepairEvidence/Receipts" / (failures["tool_receipt"] + ".json")
    retained = receipt.read_bytes()
    record(receipt, {"status": "forged"})
    refused = invoke("retry_repair", {**request, "evidence_ids": [*request["evidence_ids"], extra_source["tool_receipt"]]})
    receipt.write_bytes(retained)
    if refused["status"] != "tool_error" or len(list((shared / "EvidenceRetries").glob("*/Request.json"))) != 1:
        raise RuntimeError("changed acquisition receipt reached the provider")
    env["FIXTURE_CANDIDATE"] = "1"
    source2 = invoke("read_source", {"path": module, "start": 2, "lines": 80})
    request["evidence_ids"] = [source2["tool_receipt"], failures["tool_receipt"]]
    staged = invoke("retry_repair", request)
    if staged["status"] != "candidate" or staged["staged"] is not True:
        raise RuntimeError("protocol candidate was not staged in the isolated worktree")
    interrupted_decision = decision_root / f"Decision{number:06}"
    (interrupted_decision / "ToolResult.json").rename(interrupted_decision / "ToolResultBeforeInterruption.json")
    partial_path = run / "Worktree" / second_module
    partial_path.write_bytes((ROOT / second_module).read_bytes())
    reserved_before = len(list(shared.rglob("Request.json")))
    command([*cli, "run", "--steps", str(number)], env)
    recovered_action = read(interrupted_decision / "ToolResult.json")
    if not recovered_action["reused"] or not recovered_action["staged"] or len(list(shared.rglob("Request.json"))) != reserved_before:
        raise RuntimeError("interrupted actual tool dispatch did not recover its saved candidate without a new charge")
    original_bytes = (ROOT / module).read_bytes()
    proposed = run / "Worktree" / module
    if proposed.read_bytes() == original_bytes:
        raise RuntimeError("fixture edit did not stay in its isolated proposal")
    retry_folder = shared / "EvidenceRetries" / staged["retry_id"]
    stage_folder = retry_folder / "StageOwners" / staged["staging"]["stage_owner"]
    (stage_folder / "Staged.json").rename(stage_folder / "StagedBeforeInterruption.json")
    second_path = run / "Worktree" / second_module
    second_path.write_bytes((ROOT / second_module).read_bytes())
    count_before = len(list((shared / "EvidenceRetries").glob("*/Request.json")))
    recovered = invoke("retry_repair", request)
    if not recovered["reused"] or not recovered["staged"] or second_path.read_bytes() == (ROOT / second_module).read_bytes():
        raise RuntimeError("saved candidate did not recover partial per-module staging")
    if len(list((shared / "EvidenceRetries").glob("*/Request.json"))) != count_before:
        raise RuntimeError("partial staging recovery charged another provider call")
    (stage_folder / "Staged.json").rename(stage_folder / "StagedBeforeWholeRecovery.json")
    for path in (module, second_module):
        (run / "Worktree" / path).write_bytes((ROOT / path).read_bytes())
    recovered_whole = invoke("retry_repair", request)
    if not recovered_whole["reused"] or not recovered_whole["staged"]:
        raise RuntimeError("saved candidate before first edit did not recover")
    if len(list((shared / "EvidenceRetries").glob("*/Request.json"))) != count_before:
        raise RuntimeError("pre-staging recovery charged another provider call")
    command([sys.executable, str(ROOT / "re/automation/Investigator/ConcurrencySmoke.py"),
             str(work / "Concurrent"), str(work / "Intake.json"), str(retry_folder)])
    original_request = folder / "Request.json"
    if digest(original_request.read_bytes()) != read(work / "Intake.json")["pending"][0]["request_sha256"]:
        raise RuntimeError("old reservation changed")
    record(work / "Proof.json", {"status": "passed", "real_cli": True, "real_corpus_replay": True,
        "provider_protocol_calls": 2, "unchanged_retry_reused": True, "candidate_staged": True,
        "prior_charge_preserved": True, "native_launches": 0, "real_model_calls": 0,
        "source_only_refused": True, "changed_receipt_refused": True,
        "partial_staging_recovered": True, "consent_preserved": True,
        "pre_staging_recovered": True,
        "interrupted_tool_dispatch_recovered": True,
        "feature_and_gap_selection": True, "source_context_guidance": True,
        "concurrent_import_and_worktree_staging": True,
        "active_retry_and_offline_export": True, "empty_export": True, "unusable_captures_refused": True,
        "native_acceptance": "not_established"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--directory", type=Path)
    args = parser.parse_args()
    if args.directory:
        exercise(args.directory.resolve())
    else:
        with TemporaryDirectory() as temporary:
            exercise(Path(temporary))
