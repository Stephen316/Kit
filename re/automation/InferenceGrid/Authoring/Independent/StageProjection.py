# SPDX-License-Identifier: MIT
"""Stage one disabled capture job in a private, pre-provisioned controller."""
import argparse
from contextlib import closing
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2]), str(HERE.parents[2] / "ApplicationWorkers")]
from ExposureStore import ExposureStore
from ParentContrasts import check_training, design_record
from RegistryQualification import Clean, Digest, Load, Require, WriteNew
from CaptureTools.Catalogue.Recipes.FeatureInsertRecipes import descriptor
from CaptureTools.Catalogue.SolidWorks.SolidBatchSize import KSolidBatchCases
from Ledger import Ledger
from Records import digest, specification
from InferenceGrid.Authoring.SolidSources import ReadSolidPins
from InferenceGrid.Authoring.SubmitSolidBatch import BatchCapture
from InferenceGrid.Resume import BindGrid

RESOURCE = "application:solidworks:catalogue"


def compile_cases(root, names):
    code = """
import sys,json
sys.path[:0] = sys.argv[1:3]
from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
from InferenceGrid.FeatureSpecs import ReadSpecs
from InferenceGrid.Authoring.RecipeAccess import CanBuildRecipe
specs = ReadSpecs()["recipes"]
cases = []
for name in json.load(sys.stdin):
    if not CanBuildRecipe("solidworks", specs[name], "qualification"):
        raise ValueError("unapproved projection recipe")
    case = ValidateSolid(dict(recipe=name, parameters={}))
    if ValidateSolid(case) != case:
        raise ValueError("unstable projection compilation")
    cases.append(case)
print(json.dumps(cases, allow_nan=False))
"""
    automation = root / "re/automation"
    return json.loads(subprocess.check_output(
        [sys.executable, "-IB", "-c", code, str(automation), str(automation / "ApplicationWorkers")],
        cwd=root, input=json.dumps(names).encode(), timeout=120))


def preflight(root, run, host, cases):
    from os import environ
    from tempfile import TemporaryDirectory
    from CaptureTools.Catalogue.SolidWorks.NativeSolidEnv import NativeSolidEnv

    if sys.platform != "win32":
        raise ValueError("projection staging requires the Windows capture host")
    script = Path("re/automation/CaptureTools/Catalogue/SolidWorks/RunSolidWorks.ps1")
    Require((root / script).read_bytes() == (HERE.parents[4] / script).read_bytes(),
            "private capture launcher differs from reviewed compile-only script")
    for key in ("executable", "interop_assembly"):
        path = Path(host[key])
        Require(path.is_absolute() and path.is_file(), "missing or relative SOLIDWORKS host file")
    environment = NativeSolidEnv(host)
    shell = Path(environ["SystemRoot"]) / "System32/WindowsPowerShell/v1.0/powershell.exe"
    code = """
import sys,json
sys.path[:0] = sys.argv[1:3]
from CaptureTools.Catalogue.SolidWorks.PrepareBatch import PrepareBatch
cases = json.load(sys.stdin)
batch = PrepareBatch(cases, sys.argv[3])
if batch["cases"] != cases:
    raise ValueError("prepared projection cases differ from scheduled cases")
"""
    automation = root / "re/automation"
    with TemporaryDirectory(dir=run, prefix="Preflight-") as scratch:
        batch = Path(scratch) / "Batch"
        subprocess.run([sys.executable, "-IB", "-c", code, str(automation), str(automation / "ApplicationWorkers"),
                        str(batch)], cwd=root, input=json.dumps(cases).encode(), check=True, timeout=120)
        output = subprocess.check_output(
            [str(shell), "-NoProfile", "-NonInteractive", "-STA", "-File", str(root / script),
             "-CompileOnly", "-Batch", "-Phase", "first", "-CasePath", str(batch / "BatchManifest.json"),
             "-OutputDirectory", str(batch), "-InteropAssembly", host["interop_assembly"],
             "-ExecutablePath", host["executable"]], cwd=root, env=environment, timeout=120)
        Require(output.splitlines()[-1:] == [b"Compiled configured SOLIDWORKS authoring without starting an application"],
                "missing configured batch compile receipt")


def projection_sources(root, revision, record):
    sources = ReadSolidPins(revision, root)
    Require(Digest({row["path"]: row["sha256"] for row in sources}) == record["capture_dependencies_sha256"],
            "capture dependency roster differs from reservation")
    return sources


def schedule(admission, record, recipes, cases, host):
    required = {"verification_mode", "executable", "interop_assembly"}
    seconds = host.get("phase_seconds", 600)
    Require(required <= host.keys() <= required | {"phase_seconds", "native_environment", "capture_startup_profile"}
            and all(isinstance(host[k], str) and host[k] for k in required)
            and type(seconds) is int and 1 <= seconds <= 86400
            and host["verification_mode"] == "fresh_process" and digest(host) == admission["host_sha256"],
            "expected the pinned fresh-process host")
    names = sorted(record["programs"])
    Require(len(names) == 4 <= KSolidBatchCases and [case["recipe"] for case in cases] == names,
            "compiled cohort differs from reservation")
    pins = {row["id"]: descriptor(row)["written_recipe_sha256"] for row in recipes}
    samples = []
    for case in cases:
        name = case["recipe"]
        program = case["options"]["program"].copy()
        Require(case.get("document_kind", "part") == "part" and not case.get("prerequisites")
                and case["parameters"] == {} and program.pop("recipe_sha256") == pins[name]
                and program.pop("edits") == [] and program.pop("variants") == []
                and Digest(program) == record["programs"][name], "compiled projection program changed")
        samples.append(dict(sample="solidworks:" + digest(case)[:16], case=case))
    Require(len({row["sample"] for row in samples}) == len(names), "repeated sample identity")
    payload = dict(schema_version=3, samples=samples, host_sha256=digest(host),
                   projection=dict(baseline=admission["baseline"], store=record["training"]["store"],
                                   run=admission["run"]))
    job = BatchCapture(payload, digest(admission), admission["capture_revision"], RESOURCE, 1, {})
    return dict(job=specification(job), payload=payload)


def stage(run, plan, store, baseline):
    path = run / "Store"
    Require(path.resolve(strict=True) == path, "redirected controller store")
    job = plan["job"]
    with Ledger(path) as ledger:
        resources = list(map(tuple, ledger.db.execute("SELECT name,available,capacity FROM resources")))
        Require(resources == [(RESOURCE, 0, 1)], "private controller must have one disabled capture resource")
        jobs = list(ledger.db.execute("SELECT id,definition,state,attempts,generation FROM jobs"))
        Require(not jobs or (len(jobs) == 1 and jobs[0]["id"] == job["id"]
                and json.loads(jobs[0]["definition"]) == job and jobs[0]["state"] == "waiting_application"
                and jobs[0]["attempts"] == 0 and jobs[0]["generation"] == 1),
                "controller already contains different or active work")
        Require(not ledger.db.execute("SELECT 1 FROM attempts LIMIT 1").fetchone(),
                "private controller has previous attempts")
        BindGrid(ledger, job["inputs"]["cases"], ledger.objects.put_record(plan["payload"]))
        Require(not store.Reserve("projection-job", [baseline], digest(job)),
                "a different capture job already owns this reservation")
        ledger.submit(job)
        state, = ledger.db.execute("SELECT state FROM jobs WHERE id=?", (job["id"],)).fetchone()
        Require(state == "waiting_application", "capture was not held")


def admit_attempt(host, packet, payload):
    import sqlite3
    import time

    binding = payload["projection"]
    run = Path(binding["run"])
    database = Path(binding["store"])
    job = packet["job"]
    baseline = binding["baseline"]
    ledger = run / "Store/ledger.sqlite3"
    Require(run.resolve(strict=True) == run and host == run / "SolidWorksHost.json"
            and ledger.resolve(strict=True) == ledger and database.resolve(strict=True) == database
            and database.is_file() and len(payload["samples"]) == 4
            and job["max_attempts"] == packet["generation"] == packet["attempt"] == 1,
            "invalid private projection attempt")
    with closing(ExposureStore(database)) as store:
        store.db.execute("BEGIN IMMEDIATE")
        record = store.Frozen(baseline)
        names = [s["case"]["recipe"] for s in payload["samples"]]
        Require(record["projection_version"] == 7 and names == sorted(record["programs"]),
                "private projection roster changed")
        store.CheckOwner("projection-job", [baseline], digest(job))
        store.CheckOwner("projection", record["shape_tokens"] + ["recipe:" + n for n in names], baseline)
        check_training(store, record)
        with closing(sqlite3.connect(ledger.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            row, = db.execute("SELECT * FROM jobs")
            attempt, = db.execute("SELECT * FROM attempts")
            Require(row["state"] == "running" and row["active_attempt"] == attempt["id"]
                    and row["id"] == job["id"] == attempt["job_id"]
                    and row["definition_hash"] == digest(job) and attempt["ended"] is None
                    and row["fingerprint"] == attempt["fingerprint"] == packet["fingerprint"]
                    and row["generation"] == row["attempts"] == attempt["generation"] == attempt["number"] == 1
                    and min(row["lease_until"], row["deadline"]) > time.time(),
                    "private projection lease or attempt changed")
            cursor = store.db.execute("INSERT OR IGNORE INTO exposure VALUES ('projection-launch', ?, ?)",
                                      (baseline, packet["fingerprint"]))
            Require(cursor.rowcount == 1, "private projection launch already consumed")
            store.db.commit()


def prepare(args, store):
    admission = Load(args.admission, args.admission_sha256)
    baseline = admission["baseline"]
    frozen = store.Frozen(baseline)
    record, tokens = design_record(args.designs, frozen)
    Require(record == frozen, "reservation differs from the frozen reader or rule")
    check_training(store, record)
    store.CheckOwner("projection", tokens, baseline)
    run = Path(admission["run"])
    root = Path(admission["capture_root"])
    Require(run.resolve(strict=True) == run and root.resolve(strict=True) == root
            and not run.is_relative_to(root) and not root.is_relative_to(run),
            "expected separate absolute run and capture directories")
    Clean(root, admission["capture_revision"])
    sources = projection_sources(root, admission["capture_revision"], record)
    host = run / "SolidWorksHost.json"
    Require(digest(Load(host)) == admission["host_sha256"], "prepared host changed")
    cases = compile_cases(root, sorted(record["programs"]))
    recipes = Load(args.designs, record["designs_sha256"])["recipes"]
    config = Load(host)
    plan = schedule(admission, record, recipes, cases, config)
    preflight(root, run, config, cases)
    Require(Load(host) == config and ReadSolidPins(admission["capture_revision"], root) == sources,
            "projection host or sources changed during preflight")
    Clean(root, admission["capture_revision"])
    check_training(store, record)
    store.CheckOwner("projection", tokens, baseline)
    stage(run, plan, store, baseline)
    Require(digest(Load(host)) == admission["host_sha256"], "host changed during staging")
    WriteNew(args.output, dict(**plan, admission_sha256=args.admission_sha256, baseline=baseline,
                               source_pins=digest(sources), compiled_batch=True, capture_authorized=False,
                               status="waiting_application", publication=False))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("admission", "designs", "store", "output"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--admission-sha256", required=True)
    args = parser.parse_args()
    db = args.store.absolute() / "Exposure.sqlite3"
    Require(db.is_file() and db.resolve(strict=True) == db and not args.output.exists()
            and not args.output.is_symlink() and args.output.resolve().parent != db.parent,
            "expected reserved evidence and an unused external output")
    with closing(ExposureStore(db)) as store:
        prepare(args, store)


if __name__ == "__main__":
    main()
