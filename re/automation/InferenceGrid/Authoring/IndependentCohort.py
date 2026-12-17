from contextlib import closing
from hashlib import sha256
from pathlib import Path
import json
import shutil
import sqlite3
import subprocess
import sys
import time

from ProgressCapture import Guard, PreviouslyPlanned, Read, Worktree, Write, CaseKey
from OperationFields import Require
from RetainedCycle import ROOT, Publish


def Hash(path):
    Require(path.resolve(strict=True) == path.absolute(), "redirected input")
    return sha256(path.read_bytes()).hexdigest()


def Completed(entry):
    ledger = Path(entry["run"]) / "Store/ledger.sqlite3"
    Require(ledger.resolve(strict=True) == ledger, "redirected ledger")
    with closing(sqlite3.connect(ledger.as_uri()+"?mode=ro", uri=True)) as db:
        return db.execute("select count(*) from jobs where state='completed'").fetchone()[0]


def Execute(command, root, path):
    with path.open("xb") as log:
        return subprocess.run([sys.executable, "-B", *command], cwd=root,
                              stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT).returncode


def Run(config, output, live, resume=False, expected=None):
    config_hash = Hash(config)
    Require(expected is None or expected==config_hash, "supervisor authorization changed")
    settings = Read(config,config_hash)
    Worktree(ROOT, settings["revision"])
    supervisor = Path(settings["supervisor"])
    guard = supervisor.parent
    state = Read(guard / "Status.json", settings["snapshot"])
    capture = Path(state["source_root"])
    deployment = Read(guard / "CombinedDeployment.json", settings["deployment"])
    Require(state["source_pin"] == deployment["source_pin"] and state["local_gate"] == "passed"
            and capture == Path(deployment["source_root"]), "unreviewed capture source")
    Worktree(capture, state["source_pin"])
    selector = Path(settings["selector"])
    Worktree(selector, settings["selector_revision"])
    recovery = guard / "KnownStartupRecovery"
    modules = recovery / "Modules"
    Require({p.name: Hash(p) for p in modules.iterdir()} == settings["modules"], "host policy changed")
    sys.path.insert(0,str(modules))
    from MemoryAdmission import HasCapturePause, LaunchMemory
    from ParallelHost import ParallelHost
    import win32com.client
    wmi = win32com.client.GetObject("winmgmts:root/cimv2")
    def Free():
        return int(next(iter(wmi.ExecQuery("SELECT FreePhysicalMemory FROM Win32_OperatingSystem"))).FreePhysicalMemory)*1024

    claims = guard / "ProgressCapture"
    lock = claims / "Owner.sqlite3"
    Require(lock.resolve(strict=True) == lock, "invalid owner")
    if resume:
        Require(output.resolve(strict=True)==output and live,"invalid recovery directory")
    else:
        output.mkdir(exist_ok=False)
    with closing(sqlite3.connect(lock, timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        selection = output / "Selection"
        select = selector / "re/automation/InferenceGrid/Authoring/Independent/RunRefill.py"
        command = [select, "--supervisor", supervisor, "--store",settings["store"], "--baseline",settings["baseline"]]
        previous_runs = []
        requested = set()
        qualified = set()
        for prior_output in settings.get("prior_outputs", []):
            root = Path(prior_output["path"])
            prior_report = Read(root/"Validation.json",prior_output["validation_sha256"])
            prior_selection = root/"Selection/Selection.json"
            saved_selection = Read(prior_selection, prior_output["selection_sha256"])
            prior_snapshot = Read(root/"Snapshot.json",prior_report["snapshot_sha256"])
            Require(prior_snapshot["baseline"] == prior_report["baseline"] == saved_selection["baseline"]
                    == settings["baseline"] and prior_snapshot["status"]=="returned",
                    "different previous qualification")
            command.extend(["--reserved",prior_selection])
            requested.update(slot for slot in saved_selection["assigned"]
                             if prior_report["held"].get(slot,{}).get("reason")=="new disjoint native validation cases required")
            qualified.update(prior_report["qualified"])
            requested.difference_update(qualified)
            for entry in prior_snapshot["cohorts"]:
                directory = Path(entry["run"])
                if entry in previous_runs:
                    continue
                Require(directory.parent == root and entry["status"]=="returned"
                        and entry["completed"]==Completed(entry)>0
                        and Hash(directory/"CatalogueResult.json")==entry["result_sha256"]
                        and all(Hash(directory/key)==value for key,value in entry["hashes"].items()),
                        "prior admission or capture result changed")
                previous_runs.append(entry)
        if previous_runs:
            Require(requested,"no eligible independent refill")
            for slot in sorted(requested):
                command.extend(["--slot",slot])
        import tempfile
        if resume:
            snapshot = Read(output/"Snapshot.json")
            Require(snapshot["baseline"] == settings["baseline"] and snapshot["status"] in ("preparing","prepared","returned"),
                    "unrecoverable cohort")
            with tempfile.TemporaryDirectory(dir=output) as temp:
                fresh = Path(temp)/"Selection"
                code = Execute([*command,"--output",fresh],selector,Path(temp)/"Selector.log")
                Require(code == 0 and Read(fresh/"Selection.json") == Read(selection/"Selection.json"),
                        "refill selection changed before recovery")
                for path in fresh.glob("*Cases.json"):
                    Require(Hash(path)==Hash(selection/path.name),"refill cases changed")
        else:
            code = Execute([*command,"--output",selection],selector,output/"Selector.log")
        Require(code == 0, "selection exhausted or invalid")
        report = Read(selection/"Selection.json")
        Require(report["baseline"] == settings["baseline"] and report["snapshot_sha256"] == settings["snapshot"]
                and report["source_revision"] == settings["selector_revision"]
                and report["status"] == "ready_for_owner", "wrong selection")
        Require(not previous_runs or set(report["assigned"]) <= requested, "unexpected refill slot")
        sample_count = sum(len(v) for v in report["batches"].values())
        Require(0 < sample_count <= settings["case_limit"] and
                0 < len(report["batches"]) <= settings["batch_limit"] and
                set(report["batches"]) <= {"qualification","holdout"}, "capture allowance exceeded")
        entries = [*state["cohorts"],*previous_runs]
        last = previous_runs[-1]["before"] if previous_runs else state["last_refill_completed"]
        if not resume:
            snapshot = dict(cohorts=[], baseline=settings["baseline"], status="preparing", native_acceptance="not_established")
        if resume and snapshot["status"]=="returned":
            Require(snapshot["cohorts"][:len(previous_runs)]==previous_runs,"different qualification history")
            snapshot["cohorts"]=snapshot["cohorts"][len(previous_runs):]
        prior = {e["mode"]:e for e in snapshot["cohorts"]}
        Require(len(prior)==len(snapshot["cohorts"]) and set(prior)<=set(report["batches"]), "unexpected saved cohort")
        def Check(samples):
            Read(config,config_hash)
            Read(supervisor,report["supervisor_sha256"])
            Require(not HasCapturePause(entries) and not list(wmi.ExecQuery("SELECT ProcessId FROM Win32_Process WHERE Name='SLDWORKS.exe'")),
                    "operator pause or native owner present")
            Require(shutil.disk_usage(output).free >= 50*1024**3, "capture disk reserve")
            for sample in samples.values():
                item = sample["selection"]
                case = item["case"]
                Guard(supervisor, settings["snapshot"], item["feature"], case["recipe"])
                PreviouslyPlanned(state,case)
                for path in claims.glob("*.json"):
                    prior = Read(path)
                    Require(CaseKey(prior["normalized"]) != CaseKey(case), "case already claimed")

        for mode in ("qualification","holdout"):
            samples = report["batches"].get(mode)
            if not samples:
                continue
            previous = prior.get(mode)
            folder = output / (mode+"-"+output.name if previous_runs else mode)
            if previous:
                Require(previous["run"]==str(folder) and previous["source_pin"]==state["source_pin"]
                        and folder.resolve(strict=True)==folder
                        and all(Hash(folder/name)==h for name,h in previous["hashes"].items()),
                        "saved cohort changed")
                if previous["status"]=="returned":
                    Require(previous["completed"]==Completed(previous)>0
                            and Hash(folder/"CatalogueResult.json")==previous["result_sha256"],
                            "prior return changed")
                    entries.append(previous)
                    last=previous["before"]
                    continue
                Require(previous["status"]=="prepared", "prior admission requires owner review")
            Check(samples)
            completed = sum(Completed(e) for e in entries)
            Require(completed > last, "no completed-job progress since refill")
            policy = ParallelHost(deployment["generated_host_policy"], recovery/"State")
            host, receipt = policy.select(free_memory_bytes=Free(),budget=deployment["memory_admission"])
            Require(host and Hash(host)==receipt["sha256"], "no eligible host")
            run = capture/"re/automation/InferenceGrid/RunFeatureCatalogue.py"
            common = [run,"--directory",folder,"--batch-format","solidworks"]
            args = [*common,"--catalogue",capture/"re/solidworks/PlannerCatalog/Sources/FeaturePlan.json",
                    "--author-samples","--capture-mode",mode,"--authoring-grid","baseline",
                    "--authoring-cases",selection/(mode+"Cases.json"),"--solidworks-host",host,
                    "--workers","2","--reserved-memory-mib","5120","--max-seconds","1"]
            if not previous:
                code = Execute(args,capture,output/(mode+".prepare.log"))
                Require(code in (0,1,2), "cohort preparation failed")
            plan = Read(folder/"AuthoringPlan.json")
            Require(plan["source_revision"] == state["source_pin"] and plan["mode"] == mode and
                    plan["samples"] == {k:v["selection"] for k,v in samples.items()}, "native plan changed")
            files = ("AuthoringPlan.json","AuthoringRun.json","Supervisor.json","Registry.json",
                     "SolidWorksHost.json","AuthoringSubmissions.json")
            submissions = Read(folder/"AuthoringSubmissions.json")["submissions"]
            Require(sorted(k for row in submissions for k in row["samples"]) == sorted(samples)
                    and len({job for row in submissions for job in row["capture"]}) == 1,
                    "expected one native batch per mode")
            entry = dict(run=str(folder),name=mode,mode=mode,source_pin=state["source_pin"],
                         hashes={name:Hash(folder/name) for name in files}, memory_admission=policy.last_admission,
                         before=completed,cases=len(samples),status="prepared")
            if previous:
                Require(entry["hashes"]==previous["hashes"] and previous["memory_admission"]["selected"]==receipt,
                        "sealed host or configuration changed")
                entry=previous
                entry["before"]=completed
            else:
                snapshot["cohorts"].append(entry)
            Publish(output/"Snapshot.json",snapshot)
            if not live:
                continue
            Check(samples)
            Require(Completed(entry) == 0, "preparation executed jobs")
            Worktree(ROOT, settings["revision"])
            Worktree(capture, state["source_pin"])
            while not LaunchMemory(entry,snapshot,Free(),deployment["memory_admission"],time.time()):
                Publish(output/"Snapshot.json",snapshot)
                Require("memory_incident" not in snapshot, "sealed memory wait exhausted")
                time.sleep(10)
                Check(samples)
            snapshot.pop("admission_wait",None)
            Worktree(selector,settings["selector_revision"])
            Worktree(capture,state["source_pin"])
            Check(samples)
            Require(not HasCapturePause([entry]) and all(Hash(folder/name)==h for name,h in entry["hashes"].items()),
                    "cohort changed or paused")
            for sample in samples.values():
                case = sample["selection"]["case"]
                key = sha256(json.dumps(CaseKey(case),sort_keys=True).encode()).hexdigest()
                Write(claims/(key+".json"),dict(normalized=case,folder=str(folder),revision=state["source_pin"],
                                               baseline=report["baseline"],mode=mode))
            entry["status"]="admitted"
            Publish(output/"Snapshot.json",snapshot)
            code = Execute([*common,"--resume","--native-ready","--max-seconds","86400"],capture,output/(mode+".native.log"))
            entry.update(exit_code=code,completed=Completed(entry),status="returned")
            Publish(output/"Snapshot.json",snapshot)
            last = completed
            entries.append(entry)
            if not entry["completed"] or not (folder/"CatalogueResult.json").is_file():
                entry["status"]="held"
                break
            result = Read(folder/"CatalogueResult.json")
            Require(result["plan_sha256"] == plan["inputs_sha256"] and set(result["samples"]) == set(samples),
                    "native result roster changed")
            entry["verified"] = sum(x["native_verified"] is True for x in result["samples"].values())
            entry["result_sha256"] = Hash(folder/"CatalogueResult.json")
            Publish(output/"Snapshot.json",snapshot)
        snapshot["status"]=("held" if any(e["status"]=="held" for e in snapshot["cohorts"]) else "returned") if live else "prepared"
        if live:
            snapshot["cohorts"] = previous_runs + snapshot["cohorts"]
            Require(len(set(Path(e["run"]).name for e in snapshot["cohorts"]))==len(snapshot["cohorts"]),
                    "duplicate native run name")
        Publish(output/"Snapshot.json",snapshot)

        if live:
            return Verify(settings, output)


def Verify(settings, output):
    selector = Path(settings["selector"])
    Worktree(selector, settings["selector_revision"])
    evidence = Path(settings["store"])
    Require(evidence.name=="Exposure.sqlite3" and evidence.resolve(strict=True)==evidence, "wrong exposure store")
    snapshot = Read(output/"Snapshot.json")
    Require(snapshot["baseline"] == settings["baseline"] and snapshot["status"] in ("held","returned"),
            "unexpected verification input")
    for entry in snapshot["cohorts"]:
        if entry.get("result_sha256"):
            Require(Hash(Path(entry["run"])/"CatalogueResult.json")==entry["result_sha256"], "changed capture outcome")
    gate = selector/"re/automation/InferenceGrid/Authoring/Independent/IndependentRules.py"
    args = [gate,evidence.parent,"--output",output/"Validation.json","verify",settings["baseline"],output/"Snapshot.json"]
    code = Execute(args,selector,output/"Verify.log")
    Require(code in (0,3), "independent verifier failed")
    verdict = Read(output/"Validation.json")
    Require(verdict["baseline"]==settings["baseline"] and verdict["snapshot_sha256"]==Hash(output/"Snapshot.json"),
            "independent verification changed")
    print(json.dumps(dict(status=verdict["status"],qualified=sorted(verdict["qualified"]),held=sorted(verdict["held"]))))
    return code


if __name__ == "__main__":
    Require(len(sys.argv) in (4,5) and sys.argv[3] in ("--prepare","--capture","--resume"), "CONFIG OUTPUT --prepare or --capture")
    if len(sys.argv)==5:
        Read(Path(sys.argv[1]),sys.argv[4])
    sys.exit(Run(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).absolute(), sys.argv[3]!="--prepare",sys.argv[3]=="--resume",sys.argv[4] if len(sys.argv)==5 else None))
