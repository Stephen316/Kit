import json
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "re/automation"), str(ROOT / "src")]

from Artifacts import Artifacts
from Investigator.Evidence import Evidence
from Investigator.Native import Native
from Investigator.Storage import read, record, digest
from Investigator.NativeDepth import primary_depth
from CatalogueReplay import capture_inputs, choose_cases



def check_progress(run, shared, native, evidence):
    revision = subprocess.check_output(["git", "-C", str(ROOT), "rev-parse", "HEAD"]).decode().strip()
    profile = {"schema":1,"directory":str(run),"shared_ledger":str(shared),"controller_revision":revision,
        "native_root":str(ROOT),"native_revision":revision,"host":None,"catalogues":[],
        "authorization":{"mode":"unlimited","total_calls":None,"basis":"offline protocol process fixture","approved_at":"2026-12-09T00:00:00+00:00"},
        "image":"sha256:"+"a"*64,"model":"gpt-6.2-sol","effort":"medium","objective":"effective imported evidence fixture","no_progress_limit":3}
    config = run / "Profile.json"
    record(run / "Pause.json", {"requested_at":"fixture"})
    command = [sys.executable,"-B",str(ROOT/"re/automation/Investigator/Command.py"),"--config",str(config)]
    def invoke(*args):
        record(config,profile)
        result=subprocess.run(command+list(args),capture_output=True,timeout=180)
        if result.returncode:raise RuntimeError("imported-evidence CLI failed: "+result.stderr.decode()[-1500:])
    invoke("run")
    scope=read(run/"Manifest.json")["configuration_sha256"]
    action={"tool":"correlate","arguments":{"feature":"family:extrude:boss-base-extrude","quantity":"depth_mm","stream_id":"protocol-stream","start":0,"length":64}}
    owned=native.owned()
    def receipt(scope,number,action,result,charge):
        folder=shared/"Investigator"/scope/f"Decision{number:06}"
        record(folder/"Request.json",{"charge":charge})
        record(folder/"Response.json",{"reason":"completed protocol fixture", "action":action})
        if result is not None:record(folder/"ToolResult.json",result)
        record(folder/"Input.json",{"context":{"owned_native_captures":owned}})
        return folder
    for number in range(1,4):receipt(scope,number,action,{"status":"refuted"},number)
    def migrate(objective,action,charge):
        previous=read(run/"Manifest.json")
        profile["objective"]=objective
        authority=digest({"previous_configuration_sha256":previous["configuration_sha256"],"controller_revision":revision,"objective":objective})
        destination=digest(profile)
        folder=receipt(destination,1,action,None,charge)
        invoke("run","--steps","1","--upgrade-from",revision,"--admit-objective",authority)
        if read(run/"Status.json")["status"]!="no_progress" or (folder/"ToolIntent.json").exists():
            raise RuntimeError("controller migration reset an unchanged repetition or capability failure")
        return destination
    invoke("resume")
    effective=migrate("do not repeat correlations after native import",action,4)
    if len(evidence.catalogues)!=1 or profile["catalogues"]:
        raise RuntimeError("fixture did not exercise configured versus effective evidence")
    for number in range(2,5):
        capture={"tool":"capture","arguments":{"feature":"family:extrude:boss-base-extrude","quantity":"depth_mm","values":[number,number+10,number+20],"mode":"discovery","hypothesis":"protocol capability"}}
        receipt(effective,number,capture,{"status":"capability_unavailable","capability":"native_host"},number+3)
    next_capture={"tool":"capture","arguments":{"feature":"family:extrude:boss-base-extrude","quantity":"depth_mm","values":[31,32,33],"mode":"discovery","hypothesis":"different request same unavailable host"}}
    migrate("do not reset unavailable native capability",next_capture,8)
    if len(list(shared.rglob("Request.json")))!=8:
        raise RuntimeError("migration called or charged a provider")
    return {"effective_evidence_repeat_guard":True,"unchanged_capability_failure_guard":True,"model_calls":0}


def exercise(directory):
    directory.mkdir()
    run = directory / "Run"
    folder = run / "Native" / "protocol"
    folder.mkdir(parents=True)
    capture = folder / "Capture"
    capture.mkdir()
    shared = directory / "Shared"
    shared.mkdir()
    launcher = directory / "CatalogueExit.py"
    launcher.write_text('''import json,subprocess,sys
from pathlib import Path
root,output=Path(sys.argv[1]),Path(sys.argv[2])
sys.path.insert(0,str(root/"re/automation"))
from Artifacts import Artifacts
from CatalogueReplay import completed_result
subprocess.run([sys.executable,str(root/"re/solidworks/CatalogueEvidence/OfflineReplayFixture.py"),str(output),"fresh_process","--grouped"],check=True,stdout=subprocess.DEVNULL)
report=json.loads((output/"CatalogueResult.json").read_bytes())
store=Artifacts(output/"Store",create=False)
samples={}
for identity,sample in report["samples"].items():
    job=next(j for j in sample["jobs"] if j["kind"].startswith("capture."))
    _,records=completed_result(store,job)
    samples[identity]={"application":"solidworks","feature":"family:extrude:boss-base-extrude","case":{"id":identity.split(":")[1],**records["case"]}}
plan={"schema_version":1,"inputs_sha256":report["plan_sha256"],"samples":samples}
(output/"AuthoringPlan.json").write_text(json.dumps(plan))
(output/"Calls.json").write_text(json.dumps({"calls":1}))
raise SystemExit(2)
''')
    state = folder / "State.json"
    record(state, {"handle": "capture-protocol", "status": "launching", "output": str(capture),
                   "root": str(ROOT), "shared": str(shared),
                   "command": [sys.executable, str(launcher), str(ROOT), str(capture)]})
    subprocess.run([sys.executable, str(ROOT / "re/automation/Investigator/NativeWorker.py"), str(state)], check=True, timeout=120)
    exited = read(state)
    if exited["status"] != "exited" or exited["exit_code"] != 2 or exited["catalogue_status"] != "coverage_incomplete":
        raise RuntimeError("worker discarded the real catalogue exit or unresolved status")
    evidence = Evidence([], run)
    native = Native(ROOT, run, None, evidence, lambda: False, shared)
    observed = native.status("capture-protocol")
    if (observed["status"] != "native_evidence_available" or observed["native_stage"] != "complete"
            or observed["native_verified_cases"] != 2 or observed["child_exit_code"] != 2
            or observed["catalogue_status"] != "coverage_incomplete"):
        raise RuntimeError("verified failure evidence was discarded after catalogue exit two")
    groups = evidence.failures("family:extrude:boss-base-extrude")
    if not groups["gaps"]:
        raise RuntimeError("retained decoder failure evidence is not usable")
    measured = []
    for case in choose_cases(read(capture / "CatalogueResult.json"), []):
        _, _, _, _, bounds, _, _ = capture_inputs(case, capture / "Store")
        measured.extend(primary_depth(bound["observations"]) for bound in bounds.values())
    if set(measured) != {0.01, 0.012}:
        raise RuntimeError("the authenticated native getter schema did not retain both measured depths")
    native.status("capture-protocol")
    restarted_evidence = Evidence([], run)
    restarted = Native(ROOT, run, None, restarted_evidence, lambda: False, shared)
    if restarted.status("capture-protocol")["native_verified_cases"] != 2 or len(restarted_evidence.catalogues) != 1:
        raise RuntimeError("restart lost or duplicated imported native evidence")
    try:
        restarted.resume("capture-protocol")
    except ValueError:
        pass
    else:
        raise RuntimeError("decoder failure caused unnecessary native recapture")
    if read(capture / "Calls.json")["calls"] != 1:
        raise RuntimeError("completed native captures were rerun")
    progress_guards = check_progress(run, shared, restarted, restarted_evidence)
    report = read(capture / "CatalogueResult.json")
    job = next(job for sample in report["samples"].values() for job in sample["jobs"] if job["kind"].startswith("capture."))
    store = Artifacts(capture / "Store", create=False)
    accepted = read(store.path(job["result"]))
    store.path(accepted["output_artifacts"]["report"]["sha256"]).write_bytes(b"{}")
    try:
        Native(ROOT, run, None, Evidence([], run), lambda: False, shared)
    except ValueError:
        pass
    else:
        raise RuntimeError("tampered native report was admitted on restart")
    unused = directory / "Unused"
    unused.mkdir()
    host = directory / "Host.json"
    record(host, {"verification_mode": "document_reopen"})
    guarded = Native(ROOT, unused, host, Evidence([], unused), lambda: False, shared)
    if guarded.start("family:extrude:boss-base-extrude", "depth_mm", [17, 29, 43], "discovery")["capability"] != "independent_native_host":
        raise RuntimeError("nonindependent native host was scheduled")
    record(host, {"verification_mode": "fresh_process"})
    guarded = Native(ROOT, unused, host, Evidence([], unused), lambda: False, shared, "0" * 64)
    if guarded.start("family:extrude:boss-base-extrude", "depth_mm", [17, 29, 43], "discovery")["capability"] != "native_host_identity_changed":
        raise RuntimeError("changed native host configuration was scheduled")
    print(json.dumps({"status": "passed", "catalogue_exit": 2, "native_verified_cases": 2,
                      "failure_groups": len(groups["gaps"]), "recaptures": 0, "progress_guards":progress_guards, "native_acceptance": "not_established"}))


if __name__ == "__main__":
    exercise(Path(sys.argv[1]))
