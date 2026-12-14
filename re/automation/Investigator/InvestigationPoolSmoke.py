import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from Artifacts import Artifacts
from CatalogueReplay import completed_result
from EncoderRoundTrip.InvestigationFeed import Feed
from EncoderRoundTrip.InvestigationPool import InvestigationPool, PROGRAMME_FILES
from GapRepair.CatalogueBinding import bind_catalogue
from Investigator.Storage import digest, git, read, record
from Ledger import Ledger
from Processes import process_start


def install_provider(folder):
    folder.mkdir()
    peer = folder / "Provider.py"
    peer.write_text("#!" + sys.executable + "\n" + r'''
import json, os, sys, time
from pathlib import Path
spec = json.load(sys.stdin)
assert '--enable' in sys.argv and 'fast_mode' in sys.argv and 'service_tier="priority"' in sys.argv
assert '"failures"' not in json.dumps(spec)
name = spec['context']['objective'].split()[-1]
trace = Path(os.environ["CODEX_HOME"])
(trace / (name + ".start")).write_text(str(time.time()))
time.sleep(40 if name == 'interrupted' else 75)
(trace / (name + ".end")).write_text(str(time.time()))
response = {"reason": "process fixture", "action": {"tool": "stop", "arguments": {"summary": "fixture completed"}}}
Path(sys.argv[sys.argv.index("--output-last-message")+1]).write_text(json.dumps(response))
''', encoding="utf-8")
    if os.name == "nt":
        source = folder / "Provider.cs"
        python = json.dumps(sys.executable)
        helper = json.dumps(str(peer))
        source.write_text(r'''
using System; using System.Diagnostics;
class Provider {
 static int Main(string[] args) {
   var info = new ProcessStartInfo(PYTHON);
   info.UseShellExecute = false;
   info.Arguments = "\"" + HELPER + "\"";
   foreach (var arg in args) info.Arguments += " \"" + arg.Replace("\"", "\\\"") + "\"";
   using (var child = Process.Start(info)) { child.WaitForExit(); return child.ExitCode; }
 }
}
'''.replace("PYTHON", python).replace("HELPER", helper), encoding="utf-8")
        compiler = Path(os.environ["SystemRoot"]) / "Microsoft.NET/Framework64/v4.0.30319/csc.exe"
        subprocess.run([str(compiler), "/nologo", "/out:" + str(folder / "codex.exe"), str(source)],
                       check=True, timeout=30, capture_output=True)
    else:
        peer.rename(folder / "codex")
        (folder / "codex").chmod(0o755)


def exercise(work):
    work.mkdir(parents=True)
    native = work / "Native"
    subprocess.run(["git", "init", "--quiet", str(native)], check=True)
    catalogue_source = Path("re/solidworks/PlannerCatalog/Sources/FeaturePlan.json")
    (native / catalogue_source).parent.mkdir(parents=True)
    (native / catalogue_source).write_bytes((ROOT / catalogue_source).read_bytes())
    subprocess.run(["git", "-C", str(native), "add", catalogue_source.as_posix()], check=True)
    subprocess.run(["git", "-C", str(native), "-c", "user.name=Fixture", "-c",
                    "user.email=fixture@example.invalid", "commit", "--allow-empty", "-qm", "offline fixture"], check=True)
    revision = git(ROOT, "rev-parse", "HEAD")
    native_revision = git(native, "rev-parse", "HEAD")
    capture = work / "Programme" / "Catalogue"
    subprocess.run([sys.executable, "-B", str(ROOT / "re/solidworks/CatalogueEvidence/OfflineReplayFixture.py"),
                    str(capture), "fresh_process", "--grouped"], cwd=ROOT, timeout=120, check=True, capture_output=True)
    report_path = capture / "CatalogueResult.json"
    report = read(report_path)
    store = Artifacts(capture / "Store", create=False)
    samples = {}
    for identity, sample in report["samples"].items():
        job = next(item for item in sample["jobs"] if item["kind"].startswith("capture."))
        _, records = completed_result(store, job)
        samples[identity] = {"feature": "family:extrude:boss-base-extrude", "case": records["case"]}
    record(capture / "AuthoringPlan.json", {"inputs_sha256": report["plan_sha256"], "samples": samples})
    record(capture / "AuthoringRun.json", {"fixture": True})
    programme = capture.parent
    record(programme / "ProgrammeCataloguePlan.json", {"source_root": str(native), "source_revision": native_revision})
    catalogue = bind_catalogue(report_path, capture / "Store")
    rule = {"field": ["fixture"], "reason": "reader_gap", "owners": [], "code": None}
    request, proposal, group = [work / "Original" / name for name in ("Request.json", "Proposal.json", "Group.json")]
    record(request, {"rule": digest(rule), "catalogue_sha256": catalogue["sha256"],
                     "finding": {"reason": "reader_gap", "failures": [{"fixture": True}]}})
    record(proposal, {"status": "needs_evidence"})
    record(group, {"rule": rule, "cases": {next(iter(samples)): []}})
    pending = {}
    for name, path in zip(("request", "proposal", "group"), (request, proposal, group), strict=True):
        pending.update({name: str(path), name + "_sha256": digest(path.read_bytes())})
    shared, auth = work / "Shared", work / "Auth"
    shared.mkdir()
    auth.mkdir()
    repair = {"image": "auto", "modules": ["src/convert/adapters/solidworks/Core/Extrusion/ReadEndMode.py"],
              "guidance": "offline protocol fixture", "max_calls": 3, "share_failure_evidence": False}
    intake = work / "Intake.json"
    intake_data = {"schema": 1, "profile": repair, "pending": [pending], "catalogue": catalogue,
                   "reservations": [{"request": pending["request"], "request_sha256": pending["request_sha256"]}]}
    record(intake, intake_data)
    folder = work / "Pool"
    authority_path = work / "Admission.json"
    authorization = {"mode": "limited", "total_calls": 4, "basis": "isolated authored provider fixture",
                     "approved_at": "2026-12-09T00:00:00+00:00"}
    value = {"schema": 1, "scope": "independent_investigator", "programme": str(programme),
        "pins": {name: digest((programme / name).read_bytes()) for name in PROGRAMME_FILES},
        "native_root": str(native), "native_revision": native_revision, "controller_revision": revision,
        "shared_ledger": str(shared), "codex_home": str(auth), "authorization": authorization,
        "model": "gpt-6.2-sol", "effort": "medium", "repair_profile": repair, "directory": str(folder),
        "baseline_intake": {"manifest": str(intake), "sha256": digest(intake.read_bytes())},
        "progressive_authority": None}
    record(authority_path, value)
    pool = InvestigationPool(ROOT, authority_path, digest(authority_path.read_bytes()))
    locations = {}
    for name in ("interrupted", "first", "second"):
        key = digest(name)
        path = work / (name + ".json")
        destination = folder / "Questions" / key
        spec = {"schema": 1, "directory": str(destination), "shared_ledger": str(shared),
                "controller_revision": revision, "native_root": str(native), "native_revision": native_revision,
                "host": None, "catalogues": [], "authorization": authorization, "image": "auto",
                "model": value["model"], "effort": value["effort"], "objective": "fixture " + name,
                "no_progress_limit": 3, "repairs": {"manifest": str(intake), "sha256": digest(intake.read_bytes())}}
        record(path, spec)
        locations[name] = (key, path, destination)
    key, path, _ = locations["first"]
    wrong = work / "WrongIntake.json"
    record(wrong, {**intake_data, "profile": {**repair, "share_failure_evidence": True}})
    invalid = work / "WrongProfile.json"
    record(invalid, {**read(path), "repairs": {"manifest": str(wrong), "sha256": digest(wrong.read_bytes())}})
    try:
        pool.submit(invalid, digest(invalid.read_bytes()), key)
    except ValueError:
        pass
    else:
        raise RuntimeError("investigation admitted broadened failure consent")
    record(invalid, {**read(path), "catalogues": [catalogue]})
    try:
        pool.submit(invalid, digest(invalid.read_bytes()), key)
    except ValueError:
        pass
    else:
        raise RuntimeError("investigation admitted a caller-supplied catalogue")
    foreign = work / "Foreign"
    foreign.mkdir()
    report_copy = foreign / "CatalogueResult.json"
    report_copy.write_bytes(Path(catalogue["report"]).read_bytes())
    (foreign / "AuthoringPlan.json").write_bytes(Path(catalogue["plan"]).read_bytes())
    record(wrong, {**intake_data, "catalogue": bind_catalogue(report_copy, Path(catalogue["store"]))})
    record(invalid, {**read(path), "repairs": {"manifest": str(wrong), "sha256": digest(wrong.read_bytes())}})
    try:
        pool.submit(invalid, digest(invalid.read_bytes()), key)
    except ValueError:
        pass
    else:
        raise RuntimeError("investigation admitted a byte-identical catalogue from an unapproved path")
    with Ledger(pool.store) as ledger:
        ledger.submit_many([{"id": f"closed:{index:03}", "kind": "fixture",
                             "tool_version": revision, "rule_version": "fixture@1", "inputs": {}}
                            for index in range(101)])
        for _ in range(101):
            claim = ledger.claim("fixture")
            ledger.finish(claim["job"]["id"], claim["lease_token"], "rejected",
                          None, "fixture settled", result_record={"outcome": "rejected"})
    binary = work / "Bin"
    install_provider(binary)
    jobs = {}
    for name, (key, path, _) in locations.items():
        jobs[name] = pool.submit(path, digest(path.read_bytes()), key)["job"]["id"]
        assert pool.submit(path, digest(path.read_bytes()), key)["job"]["id"] == jobs[name]
    assert len(pool.status()["jobs"]) == 104
    feed = Feed.__new__(Feed)
    feed.output, feed.pool = work, pool
    old_path = os.environ["PATH"]
    os.environ["PATH"] = str(binary) + os.pathsep + old_path
    try:
        child = feed.start_supervisor()
    finally:
        os.environ["PATH"] = old_path
    if child is None:
        raise RuntimeError("feeder failed to launch eligible work beyond the first status page")
    try:
        deadline = time.monotonic() + 240
        progress_at = 0
        while not (auth / "interrupted.start").exists():
            if child.poll() is not None or time.monotonic() > deadline:
                raise RuntimeError("independent provider did not start")
            if time.monotonic() - progress_at >= 5:
                record(work / "Preparation.json", {"at": time.time(), "questions": {
                    name: {"checkout_materialized": (location[2] / "Sources/Checkout.json").exists(),
                           "status_published": (location[2] / "Status.json").exists()}
                    for name, location in locations.items()}})
                progress_at = time.monotonic()
            time.sleep(.1)
        status = read(locations["interrupted"][2] / "Status.json")
        if process_start(status["pid"], live=True) != status["process_start"]:
            raise RuntimeError("interrupted fixture lost its worker identity")
        os.kill(status["pid"], signal.SIGTERM if os.name == "nt" else signal.SIGKILL)
        if child.wait(timeout=600):
            raise RuntimeError("independent supervisor failed")
    finally:
        if child.poll() is None:
            child.terminate()
            child.wait(timeout=20)
    rows = {row["id"]: row for row in pool.status()["jobs"]}
    assert rows[jobs["interrupted"]]["state"] == "rejected" and rows[jobs["interrupted"]]["attempts"] == 2, rows
    assert all(rows[jobs[name]]["state"] == "completed" for name in ("first", "second")), rows
    assert len(list(shared.rglob("Request.json"))) == 4
    assert not (auth / "interrupted.end").exists()
    started = [float((auth / (name + ".start")).read_text()) for name in ("first", "second")]
    ended = [float((auth / (name + ".end")).read_text()) for name in ("first", "second")]
    assert max(started) < min(ended), (started, ended)
    record(work / "Proof.json", {"status": "passed", "concurrent_provider_processes": True,
           "same_question_idempotent": True, "interrupted_request_not_recharged": True,
           "consent_widening_refused": True, "foreign_catalogue_refused": True,
           "jobs_beyond_first_status_page": True, "real_supervisor": True, "cloud_calls": 0, "native_cad_launches": 0})


if __name__ == "__main__":
    exercise(Path(sys.argv[1]).resolve())
