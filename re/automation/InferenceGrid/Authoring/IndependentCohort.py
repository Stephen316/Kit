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


def Run(config, output, live):
    settings = Read(config)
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
    output.mkdir(exist_ok=False)
    with closing(sqlite3.connect(lock, timeout=0)) as owner:
        owner.execute("BEGIN EXCLUSIVE")
        selection = output / "Selection"
        select = selector / "re/automation/InferenceGrid/Authoring/Independent/RunRefill.py"
        command = [select, "--supervisor", supervisor, "--store",settings["store"], "--baseline",settings["baseline"]]
        code = Execute([*command,"--output",selection],selector,output/"Selector.log")
        Require(code == 0, "selection exhausted or invalid")
        report = Read(selection/"Selection.json")
        Require(report["baseline"] == settings["baseline"] and report["snapshot_sha256"] == settings["snapshot"]
                and report["source_revision"] == settings["selector_revision"]
                and report["status"] == "ready_for_owner", "wrong selection")
        entries = list(state["cohorts"])
        last = state["last_refill_completed"]
        snapshot = dict(cohorts=[], baseline=settings["baseline"], status="preparing", native_acceptance="not_established")
        def Check(samples):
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
            Check(samples)
            completed = sum(Completed(e) for e in entries)
            Require(completed > last, "no completed-job progress since refill")
            policy = ParallelHost(deployment["generated_host_policy"], recovery/"State")
            host, receipt = policy.select(free_memory_bytes=Free(),budget=deployment["memory_admission"])
            Require(host and Hash(host)==receipt["sha256"], "no eligible host")
            folder = output / mode
            run = capture/"re/automation/InferenceGrid/RunFeatureCatalogue.py"
            common = [run,"--directory",folder,"--batch-format","solidworks"]
            args = [*common,"--catalogue",capture/"re/solidworks/PlannerCatalog/Sources/FeaturePlan.json",
                    "--author-samples","--capture-mode",mode,"--authoring-grid","baseline",
                    "--authoring-cases",selection/(mode+"Cases.json"),"--solidworks-host",host,
                    "--workers","2","--reserved-memory-mib","5120","--max-seconds","1"]
            code = Execute(args,capture,output/(mode+".prepare.log"))
            Require(code in (0,1,2), "cohort preparation failed")
            plan = Read(folder/"AuthoringPlan.json")
            Require(plan["source_revision"] == state["source_pin"] and plan["mode"] == mode and
                    plan["samples"] == {k:v["selection"] for k,v in samples.items()}, "native plan changed")
            files = ("AuthoringPlan.json","AuthoringRun.json","Supervisor.json","Registry.json",
                     "SolidWorksHost.json","AuthoringSubmissions.json")
            entry = dict(run=str(folder),name=mode,mode=mode,source_pin=state["source_pin"],
                         hashes={name:Hash(folder/name) for name in files}, memory_admission=policy.last_admission,
                         before=completed,cases=len(samples),status="prepared")
            snapshot["cohorts"].append(entry)
            Publish(output/"Snapshot.json",snapshot)
            if not live:
                continue
            Check(samples)
            Worktree(capture, state["source_pin"])
            Require(LaunchMemory(entry,{},Free(),deployment["memory_admission"],time.time()),"memory hold")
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
            Require(entry["completed"] > 0 and (folder/"CatalogueResult.json").is_file(), "native cohort stalled")
        snapshot["status"]="returned" if live else "prepared"
        Publish(output/"Snapshot.json",snapshot)


if __name__ == "__main__":
    Require(len(sys.argv)==4 and sys.argv[3] in ("--prepare","--capture"), "CONFIG OUTPUT --prepare or --capture")
    Run(Path(sys.argv[1]).resolve(strict=True), Path(sys.argv[2]).absolute(), sys.argv[3]=="--capture")

