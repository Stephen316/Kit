import argparse
import json
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]
from Investigator.Storage import read, record, digest, git


def command(args, env, cwd):
    result = subprocess.run(args, cwd=cwd, env=env, capture_output=True, timeout=180)
    if result.returncode not in (0, 1, 2):
        raise RuntimeError(result.stderr.decode(errors="replace")[-1600:])
    return result


def exercise(work, helpers, migration=False):
    sys.path.insert(0, str(helpers.parents[2]))
    from tests.CliResearch.CatalogueReplay.RepairTests import BuildCheckout, RepairEnv
    work.mkdir(parents=True)
    setup = subprocess.run([sys.executable, str(ROOT / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py"),
        str(work / "Capture"), "fresh_process", "--grouped"], capture_output=True, timeout=120)
    if setup.returncode:
        raise RuntimeError(setup.stderr.decode(errors="replace"))
    checkout = BuildCheckout(work, ROOT, CapturePriority=True)
    profile = work / "Profile.json"
    record(profile, {"image": "sha256:" + "a" * 64,
        "modules": ["src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"],
        "guidance": "independently authored queue protocol fixture", "max_calls": 1})
    env = {**RepairEnv(work, UseDocker=False), "KIT_CAPTURE_PRIORITY": "1",
           "KIT_CAPTURE_PRIORITY_READER_FAILURE": "1",
           "PYTHONPATH": os.pathsep.join([str(ROOT / "re/automation"), str(ROOT / "src"), str(ROOT / "Cli")]),
           "FIXTURE_PYTHON": sys.executable}
    env.pop("KIT_SOLIDWORKS_REPAIR_PROFILE", None)
    if migration:
        env["KIT_CAPTURE_PRIORITY_PAUSE"] = "1"
    if os.name == "nt":
        binary = work / "Bin"
        shim = binary / "Provider.cs"
        shim.write_text('''using System; using System.Diagnostics; using System.IO;
class Provider { static int Main(string[] args) {
var own=Process.GetCurrentProcess().MainModule.FileName;
var script=Path.Combine(Path.GetDirectoryName(own),Path.GetFileNameWithoutExtension(own));
var info=new ProcessStartInfo(Environment.GetEnvironmentVariable("FIXTURE_PYTHON"));
info.UseShellExecute=false; info.Arguments="\\\""+script+"\\\"";
foreach(var arg in args) info.Arguments+=" \\\""+arg.Replace("\\\"","\\\\\\\"")+"\\\"";
using(var process=Process.Start(info)){process.WaitForExit();return process.ExitCode;}
} }''')
        for name in ("codex", "docker"):
            built = subprocess.run([str(Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"),
                "/nologo", "/out:" + str(binary / (name + ".exe")), str(shim)], capture_output=True, timeout=30)
            if built.returncode:
                raise RuntimeError(built.stdout.decode(errors="replace"))
    cli = [sys.executable, "-m", "KitCli", "run", "--root", str(checkout), "solidworks",
           "--directory", str(work / "Programme"), "--codex-repair", str(profile)]
    first = command([*cli, "--catalogue", "fixture", "--solidworks-host", str(work / "Host.json")], env, work)
    if migration:
        return migrate(work, checkout, first, env)
    if first.returncode != 1:
        raise RuntimeError("actual exited native protocol worker did not retain its failure: " + first.stderr.decode(errors="replace")[-1000:])
    result = json.loads(first.stdout)
    if not result.get("capture_priority") or result["repairs"]["pending_snapshots"]:
        raise RuntimeError("normal default did not drain independent repair work")
    entries = list((work / "Programme/RepairQueue").glob("*.Result.json"))
    if len(entries) < 2 or any(read(path)["status"] == "blocked_by_prior_repair" for path in entries):
        raise RuntimeError("one blocked repair prevented another eligible sealed snapshot")
    receipts = {str(path): digest(path.read_bytes()) for path in (work / "Programme").glob("CatalogueChunk*Receipt.json")}
    before = (work / "Calls.log").read_bytes()
    repeated = command([*cli, "--resume"], env, work)
    if repeated.returncode != 1 or (work / "Calls.log").read_bytes() != before:
        raise RuntimeError("resume restarted unchanged exhausted native or quarantined repair work")
    if not all(digest(Path(path).read_bytes()) == pin for path, pin in receipts.items()):
        raise RuntimeError("worker recovery changed sealed history")
    trace = before.decode().splitlines()
    if trace.count("catalogue-child") != 2 or trace.count("codex") != 1 or trace.count("native-repair-overlap") != 1:
        raise RuntimeError("actual provider and resumed native worker did not overlap independently")
    settings = read(profile)
    record(profile, {**settings, "max_calls": 2})
    increased = command([*cli, "--resume"], env, work)
    after_increase = (work / "Calls.log").read_bytes()
    if after_increase.decode().splitlines().count("codex") != 2:
        raise RuntimeError("authorized budget increase did not admit exactly one newly eligible repair")
    command([*cli, "--resume"], env, work)
    if (work / "Calls.log").read_bytes() != after_increase:
        raise RuntimeError("unchanged increased budget restarted quarantined work")
    from Ledger import Ledger
    from EncoderRoundTrip.NativeWorkPolicy import publish
    programme = work / "Programme"
    with Ledger(programme / "Catalogue/Store", create=True) as ledger:
        ledger.submit_many([{"id": "fixture:quarantined", "kind": "capture.catalogue.solidworks.batch",
            "tool_version": "fixture@1", "rule_version": "fixture@1", "inputs": {}, "options": {}}])
    publish(programme, result["plan_sha256"], read(programme / "CapturePriorityController.json"),
            {"status": "failed", "quarantined_native_chunk": True, "blocked_reason": "unchanged native no-progress fixture"})
    if read(programme / "NativeWorkPolicy.json")["reason"] != "unchanged_native_no_progress_quarantined":
        raise RuntimeError("terminal policy instructed recovery of an unchanged quarantined native item")
    record(work / "Proof.json", {"status": "passed", "default_capture_priority": True,
        "actual_exited_worker_recovered": True, "slow_repair_overlap": True,
        "blocked_item_did_not_block_next": True, "unchanged_stalled_items_not_restarted": True,
        "authorized_budget_increase_reconsidered": True,
        "terminal_quarantine_reason_preserved": True,
        "sealed_history_preserved": True, "native_protocol_children": 2, "cloud_calls": 0,
        "native_acceptance": "not_established"})


def migrate(work, checkout, first, env):
    programme = work / "Programme"
    if json.loads(first.stdout).get("status") != "paused":
        raise RuntimeError("actual native protocol process did not seal its graceful pause")
    binding = programme / "CapturePriorityController.json"
    original = read(binding)
    snapshot = {str(path): digest(path.read_bytes()) for path in programme.glob("CatalogueChunk*Receipt.json")}
    plan = programme / "ProgrammeCataloguePlan.json"
    plan_pin = digest(plan.read_bytes())
    entry = next(read(path) for path in (programme / "RepairQueue").glob("*.json") if "repair_state" in read(path))
    shared = Path(entry["repair_state"])
    old_requests = {str(path): digest(path.read_bytes()) for path in shared.rglob("Request.json")}
    authority = {"schema": 1, "plan_sha256": plan_pin, "previous_controller_sha256": digest(binding.read_bytes()),
        "controller_root": str(ROOT), "controller_revision": git(ROOT, "rev-parse", "HEAD"),
        "native_root": str(checkout), "native_revision": original["native_revision"], "shared_ledger": str(shared),
        "ledger_role": "programme_repair",
        "authorization": "explicit source-bound process fixture controller upgrade", "policy": {"always_keep_useful_native_work": True}}
    descriptor = work / "ControllerAdmission.json"
    record(descriptor, authority)
    pin = digest(descriptor.read_bytes())
    wrong = work / "WrongLedger"
    wrong.mkdir()
    wrong_descriptor = work / "WrongAdmission.json"
    record(wrong_descriptor, {**authority, "shared_ledger": str(wrong)})
    refused = command([sys.executable, str(ROOT / "re/automation/EncoderRoundTrip/Programme.py"), "--root", str(ROOT),
        "--native-root", str(checkout), "--directory", str(programme), "--resume", "--capture-priority",
        "--admit-controller", str(wrong_descriptor), "--admission-sha256", digest(wrong_descriptor.read_bytes())], env, work)
    if refused.returncode != 1 or read(binding) != original or (wrong / "Repair.lock").exists():
        raise RuntimeError("wrong programme ledger was accepted or acquired")
    code = '''import sys
from pathlib import Path
from EncoderRoundTrip import ControllerAdmission as module
from EncoderRoundTrip.CatalogueProgramme import main
original=module.record
def interrupted(path,value):
 if Path(path).name=="Receipt.json":raise InterruptedError("process fixture after controller switch")
 return original(path,value)
module.record=interrupted
main(Path(sys.argv[1]),Path(sys.argv[2]),3600,[],True,False,False,capture_priority=True,controller_root=Path(sys.argv[3]),controller_admission=(Path(sys.argv[4]),sys.argv[5]))
'''
    failed = subprocess.run([sys.executable, "-c", code, str(checkout), str(programme), str(ROOT), str(descriptor), pin],
                            cwd=ROOT, env=env, capture_output=True, timeout=60)
    if failed.returncode == 0 or read(binding)["controller_revision"] != authority["controller_revision"]:
        raise RuntimeError("actual migration interruption boundary was not reached: " + failed.stderr.decode(errors="replace")[-1800:])
    cli = [sys.executable, str(ROOT / "re/automation/EncoderRoundTrip/Programme.py"), "--root", str(ROOT),
           "--native-root", str(checkout), "--directory", str(programme), "--resume", "--capture-priority",
           "--admit-controller", str(descriptor), "--admission-sha256", pin]
    plain = command(cli[:-4], env, work)
    if plain.returncode != 1 or read(binding)["controller_revision"] != authority["controller_revision"]:
        raise RuntimeError("plain resume bypassed prepared admission custody")
    original_request_path = Path(next(iter(old_requests)))
    original_request_bytes = original_request_path.read_bytes()
    record(original_request_path, {"tampered": True})
    tampered = command(cli, env, work)
    original_request_path.write_bytes(original_request_bytes)
    if tampered.returncode != 1 or (programme / "ActiveControllerAdmission.json").exists():
        raise RuntimeError("tampered prior charge passed interrupted admission recovery")
    reservation = '''from pathlib import Path
from Investigator.Storage import reserve
import sys
shared=Path(sys.argv[1])
reserve(shared,shared/"Independent"/"Decision1",{"mode":"unlimited","total_calls":None,"basis":"actual independent process reservation after admission interruption","approved_at":"2026-12-09T00:00:00+00:00"},lambda:False)
'''
    added = subprocess.run([sys.executable, "-c", reservation, str(shared)], cwd=ROOT, env=env, capture_output=True, timeout=30)
    if added.returncode:
        raise RuntimeError(added.stderr.decode(errors="replace"))
    resumed = command(cli, env, work)
    if resumed.returncode not in (0, 1, 2):
        raise RuntimeError("same-checkpoint admission could not recover and resume")
    receipt = read(programme / "ActiveControllerAdmission.json")
    if receipt["native_before_sha256"] != receipt["native_after_sha256"] or receipt["native_executor_changed"] or not receipt["appended_requests"]:
        raise RuntimeError("controller-only migration changed native checkpoint custody")
    if digest(plan.read_bytes()) != plan_pin or not all(digest(Path(path).read_bytes()) == value for path, value in snapshot.items()):
        raise RuntimeError("migration rewrote original plan or sealed history")
    if not all(digest(Path(path).read_bytes()) == value for path, value in old_requests.items()):
        raise RuntimeError("migration changed earlier model charges")
    if not (programme / "NativeWorkPolicy.json").is_file():
        raise RuntimeError("admitted controller did not publish its applied native policy")
    record(work / "Proof.json", {"status": "passed", "real_cli": True, "graceful_pause_sealed": True,
        "same_checkpoint_resumed": True, "interrupted_admission_recovered": True,
        "plain_resume_refused_partial_admission": True,
        "wrong_programme_ledger_refused": True,
        "independent_append_after_crash_retained": True, "prior_charge_tampering_refused": True,
        "native_executor_changed": False, "original_plan_and_receipts_unchanged": True,
        "prior_charges_unchanged": True, "native_policy_published": True,
        "cloud_calls": 0, "native_acceptance": "not_established"})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--directory", type=Path, required=True)
    parser.add_argument("--helpers", type=Path, required=True)
    parser.add_argument("--migration", action="store_true")
    args = parser.parse_args()
    exercise(args.directory.resolve(), args.helpers.resolve(), args.migration)
