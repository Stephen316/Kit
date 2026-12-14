import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time


PIN_FILES = {
    "ProgrammeCataloguePlan.json", "Catalogue/AuthoringPlan.json",
    "Catalogue/AuthoringRun.json",
}
INTAKE_RULE = "sealed-checkpoint-intake@1"


def validated_programme(programme, native_root, pins):
    from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import file_pin, owned_path
    from Corpus import git
    from Records import digest, read_record

    programme, native_root = (Path(path).resolve(strict=True) for path in (programme, native_root))
    if set(pins) != PIN_FILES or any(file_pin(owned_path(programme, name)) != pin for name, pin in pins.items()):
        raise ValueError("progressive checkpoint admission differs from the original programme pins")
    saved = read_record(programme / "ProgrammeCataloguePlan.json")
    if (Path(saved["source_root"]) != native_root
            or git(native_root, "rev-parse", "HEAD").decode().strip() != saved["source_revision"]):
        raise ValueError("checkpoint publication requires the original native checkout")
    args = saved["arguments"]
    modes = [
        argument.split("=", 1)[1] if "=" in argument else args[index + 1]
        for index, argument in enumerate(args)
        if argument == "--capture-mode" or argument.startswith("--capture-mode=")
    ]
    if modes != ["discovery"]:
        raise ValueError("progressive evidence requires an explicit discovery programme")
    catalogue = owned_path(programme, "Catalogue")
    plan = read_record(catalogue / "AuthoringPlan.json")
    run = read_record(catalogue / "AuthoringRun.json")
    host_path = owned_path(catalogue, "SolidWorksHost.json")
    host = read_record(host_path)
    if (plan["source_revision"] != saved["source_revision"] or digest(plan) != run["plan_sha256"]
            or digest(host) != run["runtime_pins"].get(str(host_path))
            or host.get("verification_mode") != "fresh_process" or not host.get("desktop_workers")):
        raise ValueError("checkpoint publication requires the pinned fresh-process desktop authoring run")
    for name, pin in run["runtime_pins"].items():
        path = Path(name)
        if digest(read_record(owned_path(catalogue, path.relative_to(catalogue)))) != pin:
            raise ValueError("checkpoint publication detected changed original runtime inputs")
    return catalogue, plan, run, host


def active_attempt(catalogue, run, checkpoint, revision, common_binding):
    from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import owned_path
    from InferenceInputs import read_json_input
    from InferenceSession import read_session
    from Records import digest, read_record

    capture = owned_path(catalogue, checkpoint["capture"])
    relative = capture.relative_to(catalogue)
    if len(relative.parts) != 3 or relative.parts[0] != "NativeAttempts" or capture.name != "Capture":
        raise ValueError("checkpoint capture is outside its original owned attempt")
    config = read_record(owned_path(catalogue, Path(run["config"]).relative_to(catalogue)))
    state = owned_path(catalogue, Path(config["state"]).relative_to(catalogue))
    sessions = owned_path(state, "sessions")
    database = owned_path(catalogue, "Store/ledger.sqlite3")
    with sqlite3.connect(database.as_uri() + "?mode=ro", uri=True) as db:
        for path in sessions.glob("*/job.json"):
            try:
                session = owned_path(sessions, path.parent.name)
                packet, execution = read_session(session)
                job = packet["job"]
                if (job["kind"] != "capture.catalogue.solidworks.batch" or job["tool_version"] != revision
                        or digest({**common_binding, "execution": execution}) != checkpoint["binding_sha256"]):
                    continue
                row = db.execute(
                    "SELECT state,generation,attempts,fingerprint,definition_hash FROM jobs WHERE id=?", (job["id"],)
                ).fetchone()
                if row != ("running", packet["generation"], packet["attempt"], execution["fingerprint"], digest(job)):
                    continue
                cases = read_json_input(session, packet["inputs"]["cases"])
                if digest(cases) == job["options"]["cases_sha256"]:
                    return capture, packet, execution, cases["samples"]
            except FileNotFoundError:
                continue
    raise ValueError("checkpoint session is no longer the active original batch")


def native_source_pins(root, revision):
    from Corpus import git
    from InferenceGrid.Authoring import SolidSources

    names = SolidSources.SolidSourceSet(root, revision)
    queries = [revision + ":" + name for name in names]
    if any("\n" in query or "\r" in query for query in queries):
        raise ValueError("native source inventory contains invalid record paths")
    response = git(root, "cat-file", "--batch", input_data=("\n".join(queries) + "\n").encode())
    blobs = {}
    offset = 0
    for query in queries:
        end = response.index(b"\n", offset)
        header = response[offset:end].split()
        if len(header) != 3 or header[1] != b"blob":
            raise ValueError("native source inventory lacks its pinned Git blob")
        offset = end + 1
        size = int(header[2])
        blobs[query] = response[offset:offset + size]
        offset += size
        if response[offset:offset + 1] != b"\n":
            raise ValueError("native source batch read did not return a whole blob")
        offset += 1
    if offset != len(response):
        raise ValueError("native source batch read returned an unexpected roster")
    previous = SolidSources.git
    try:
        SolidSources.git = lambda repository, command, query: blobs[query]
        return SolidSources.ReadSolidPins(revision, root)
    finally:
        SolidSources.git = previous


def prepare(request, staging):
    from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import CatalogueCheckpoints, file_pin, owned_path
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    from InferenceGrid.Authoring.PackNative import PackNative
    from Records import digest, read_record
    from Sessions import write_private

    programme = Path(request["programme"])
    native_root = Path(request["native_root"])
    catalogue, plan, run, host = validated_programme(programme, native_root, request["pins"])
    checkpoint_path = owned_path(catalogue, request["checkpoint"])
    relative = checkpoint_path.relative_to(catalogue)
    pin = file_pin(checkpoint_path)
    checkpoint = read_record(checkpoint_path)
    if (len(relative.parts) != 3 or relative.parts[0] != "NativeCheckpoints"
            or checkpoint_path.suffix != ".json" or checkpoint_path.stem != digest(checkpoint)
            or checkpoint.get("schema") != 1 or checkpoint.get("exhausted") is not None
            or checkpoint_path.parent.name != checkpoint["binding_sha256"]
            or Path(checkpoint["group_manifest"]).name != checkpoint["group_manifest"]):
        raise ValueError("progressive publication requires a sealed successful desktop checkpoint")
    revision = plan["source_revision"]
    source_pins = native_source_pins(native_root, revision)
    # Reuse the native inspection contract without creating namespaces in the live capture tree.
    inspector = object.__new__(CatalogueCheckpoints)
    inspector.run = catalogue
    inspector.stock = owned_path(native_root, "re/solidworks/examples/.SLDPRT/example.SLDPRT")
    common_binding = {
        "source_pins_sha256": digest(source_pins), "host_sha256": digest(host),
        "native_binaries_sha256": {key: file_pin(Path(host[key]).resolve(strict=True))
                                   for key in ("executable", "interop_assembly")},
    }
    capture, packet, execution, samples = active_attempt(catalogue, run, checkpoint, revision, common_binding)
    inspector.binding = {**common_binding, "execution": execution}
    roster = {}
    for sample in samples:
        identity, case = sample["sample"], sample["case"]
        selection = plan["samples"][identity]
        if (selection["application"] != "solidworks" or identity != "solidworks:" + digest(case)[:16]
                or case != {key: value for key, value in selection["case"].items() if key != "id"}
                or case["recipe"] in {"P02", "P05"} or ValidateSolid(case) != case):
            raise ValueError("checkpoint roster includes an unauthorized or mismatched discovery case")
        roster[digest(case)] = identity
    manifest = owned_path(capture, checkpoint["group_manifest"])
    current, reports = inspector._inspect(capture, manifest, set(roster), None)
    if current != checkpoint:
        raise ValueError("checkpoint evidence changed or lacks successful fresh-process observations")
    rows = []
    for case_hash, report in sorted(reports.items()):
        if report.get("verification_mode") != "fresh_process" or "native_rejection" in report:
            continue
        if any(checkpoint["files"].get(Path(archive["path"]).relative_to(capture).as_posix()) != archive["sha256"]
               for archive in report["archives"]):
            raise ValueError("checkpoint seal does not cover every accepted archive")
        identity = roster[case_hash]
        work = staging / identity.split(":")[1] / "work"
        work.mkdir(parents=True)
        bundle, archives = PackNative(work, report)
        native_report = work / "NativeReport.json"
        native_report.write_text(json.dumps({**report, "desktop_checkpoint": {
            "sha256": checkpoint_path.stem, "reused": True,
        }}, sort_keys=True), encoding="utf-8")
        artifacts = {
            role: {"path": path.name, "sha256": file_pin(path), "size_bytes": path.stat().st_size}
            for role, path in (("bundle", bundle), ("report", native_report))
        }
        rows.append({"sample": identity, "case": report["case"], "archives": archives, "artifacts": artifacts})
    if file_pin(checkpoint_path) != pin:
        raise ValueError("checkpoint seal changed during validation")
    write_private(staging / "Prepared.json", {
        "checkpoint_sha256": checkpoint_path.stem, "checkpoint_raw_sha256": pin,
        "original_job": packet["job"]["id"], "original_generation": packet["generation"],
        "original_attempt": packet["attempt"], "original_execution": execution,
        "source_pins": source_pins, "cases": rows,
    })


def publish_case(state, row, prepared, plan, pins, staging, process):
    from InferenceGrid.Resume import BindGrid
    from PriorityClaims import runnable_jobs
    from Records import digest, specification
    from Sessions import write_private

    identity = row["sample"]
    lineage = digest([pins["ProgrammeCataloguePlan.json"], identity])
    intake, decoder = "checkpoint-intake:" + lineage, "checkpoint-decode:" + lineage
    existing = state.db.execute("SELECT state,definition,result FROM jobs WHERE id=?", (intake,)).fetchone()
    if existing is not None:
        if existing["state"] != "completed" or json.loads(existing["definition"])["rule_version"] != INTAKE_RULE:
            raise ValueError("checkpoint intake job identity already has another owner")
        state.objects.verify(existing["result"])
        accepted = json.loads(state.objects.path(existing["result"]).read_bytes())
        records = accepted["result"]["records"]
        provenance = records.get("checkpoint_intake", {})
        if (accepted["result"]["outcome"] != "completed" or records.get("case") != row["case"]
                or provenance.get("sample") != identity or provenance.get("programme_pins") != pins
                or records.get("verification_mode") != "fresh_process"
                or records.get("native_verified") is not True):
            raise ValueError("checkpoint intake custody differs from its first admitted evidence")
        return intake, decoder
    original = state.db.execute(
        "SELECT state,generation,attempts,fingerprint FROM jobs WHERE id=?", (prepared["original_job"],)
    ).fetchone()
    execution = prepared["original_execution"]
    if original is None or tuple(original) != ("running", prepared["original_generation"],
                                               prepared["original_attempt"], execution["fingerprint"]):
        return None
    maximum = state.db.execute("SELECT value FROM settings WHERE key='max_running'").fetchone()[0]
    if state.db.execute("SELECT COUNT(*) FROM jobs WHERE state='running'").fetchone()[0] >= maximum:
        return None
    custody = {key: value for key, value in prepared.items() if key not in {"source_pins", "cases"}}
    custody.update({"sample": identity, "artifacts": row["artifacts"], "programme_pins": pins})
    custody_pin = state.objects.put_record(custody)
    binding = "checkpoint-seal:" + lineage
    BindGrid(state, binding, custody_pin)
    revision = plan["source_revision"]
    job = specification({
        "id": intake, "kind": "capture.catalogue.solidworks", "rule_version": INTAKE_RULE,
        "tool_version": revision, "inputs": {"checkpoint": binding}, "options": {},
        "lease_seconds": 60, "timeout_seconds": 60,
    })
    state.submit_many([job])
    saved = next((candidate for candidate in runnable_jobs(state, None, grouped=True)
                  if candidate["id"] == intake), None)
    if saved is None:
        raise ValueError("checkpoint intake did not become claimable")
    state.verify_job(saved)
    claim = state.issue_claim(saved, job, "checkpoint:sealed-intake", None)
    reason = "admitted existing sealed fresh-process evidence through the checkpoint intake"
    accepted_execution = {
        "definition_sha256": digest(job), "fingerprint": claim["fingerprint"],
        "rule_version": INTAKE_RULE, "tool_version": revision,
        "input_sha256": {"checkpoint": custody_pin},
    }
    records = {
        "application": "solidworks", "case": row["case"], "archives": row["archives"],
        "verification_mode": "fresh_process", "native_verified": True,
        "execution": accepted_execution, "source_pins": prepared["source_pins"],
        "checkpoint_intake": custody,
    }
    result = {
        "session_version": 1, "error": None, "stderr_tail": None,
        "receipt": {**process, "receipt_version": 1, "job_id": intake, "kind": job["kind"],
                    "attempt": claim["attempt"], "exit_status": 0, "orphan": False,
                    "stop_reason": None, "intake_role": INTAKE_RULE},
        "result": {"outcome": "completed", "reason": reason, "records": records, "artifacts": row["artifacts"]},
    }
    finish = staging / identity.split(":")[1] / "Finish.json"
    write_private(finish, result)
    state.finish(intake, claim["lease_token"], "completed", finish, reason,
                 output_root=finish.parent / "work", result_record=result)
    state.submit_many([{
        "id": decoder, "kind": "catalogue.decode", "depends_on": [intake],
        "rule_version": INTAKE_RULE, "tool_version": revision,
        "options": {"application": "solidworks"},
        "inputs": {"native.accepted": {"dependency": intake},
                   "bundle": {"dependency": intake, "artifact": "bundle"},
                   "native.report": {"dependency": intake, "artifact": "report"}},
    }])
    return intake, decoder


def snapshot_catalogue(catalogue, plan, pins, output, samples, checkpoint, raw_pin):
    from ApplicationWorkers.ApplicationProtocol import write_new, write_record
    from GapRepair.CatalogueBinding import bind_catalogue
    from Records import digest, read_record
    from hashlib import sha256

    report = {"schema_version": 1, "status": "coverage_incomplete", "plan_sha256": plan["inputs_sha256"],
              "samples": samples, "native_verified_samples": len(samples), "portable_complete": False,
              "checkpoint_sha256": checkpoint, "checkpoint_raw_sha256": raw_pin}
    snapshot = output / digest(report)
    snapshot.mkdir(parents=True, exist_ok=True)
    plan_path = snapshot / "AuthoringPlan.json"
    if not plan_path.exists():
        raw = (catalogue / "AuthoringPlan.json").read_bytes()
        if sha256(raw).hexdigest() != pins["Catalogue/AuthoringPlan.json"]:
            raise ValueError("original plan bytes changed before snapshot publication")
        write_new(plan_path, raw)
    elif sha256(plan_path.read_bytes()).hexdigest() != pins["Catalogue/AuthoringPlan.json"]:
        raise ValueError("progressive checkpoint author plan changed")
    report_path = snapshot / "CatalogueResult.json"
    if not report_path.exists():
        write_record(report_path, report)
    elif read_record(report_path) != report:
        raise ValueError("progressive checkpoint publication journal changed")
    return {"status": "published", "cases": len(samples),
            "catalogue": bind_catalogue(report_path, catalogue / "Store")}


def recover_catalogue(programme, native_root, pins, checkpoint, output, supplemental):
    from Artifacts import Artifacts
    from CatalogueReplay import completed_result
    from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import owned_path
    from InferenceInputs import parse_metadata, read_file, sha256
    from Records import digest
    from StoreRead import read_store
    from Supervisor import lock

    catalogue, plan, _, _ = validated_programme(programme, native_root, pins)
    checkpoint_path = owned_path(catalogue, Path(checkpoint).absolute().relative_to(catalogue))
    relative = checkpoint_path.relative_to(catalogue)
    raw = read_file(checkpoint_path, 1024 * 1024)
    seal = parse_metadata(raw)
    seal_hash = digest(seal)
    raw_pin = sha256(raw)
    if (len(relative.parts) != 3 or relative.parts[0] != "NativeCheckpoints"
            or checkpoint_path.stem != seal_hash or checkpoint_path.parent.name != seal["binding_sha256"]
            or seal["schema"] != 1 or seal["exhausted"] is not None):
        raise ValueError("committed recovery requires its authenticated successful checkpoint")
    store = catalogue / "Store"
    objects = Artifacts(store, create=False)
    samples = {}
    with read_store(owned_path(store, "ledger.sqlite3"), None, (4,), timeout=0.25) as db:
        for case_hash, outcome in seal["outcomes"].items():
            identity = "solidworks:" + case_hash[:16]
            row = plan["samples"].get(identity)
            if outcome is not None or not row or row.get("application") != "solidworks":
                continue
            case = {key: value for key, value in row["case"].items() if key != "id"}
            if digest(case) != case_hash or case["recipe"] in {"P02", "P05"}:
                raise ValueError("committed checkpoint case differs from its admitted discovery plan")
            lineage = digest([pins["ProgrammeCataloguePlan.json"], identity])
            intake, decoder = "checkpoint-intake:" + lineage, "checkpoint-decode:" + lineage
            accepted = supplemental.get(intake)
            decoded = supplemental.get(decoder)
            if accepted is None:
                continue
            accepted_result, records = completed_result(objects, accepted)
            custody = records["checkpoint_intake"]
            if (custody["checkpoint_sha256"], custody["checkpoint_raw_sha256"]) != (seal_hash, raw_pin):
                continue
            inputs = records["execution"]["input_sha256"]
            artifacts = accepted_result["output_artifacts"]
            if (custody["sample"] != identity or custody["programme_pins"] != pins or records["case"] != case
                    or records["application"] != "solidworks" or records["verification_mode"] != "fresh_process"
                    or records["native_verified"] is not True or accepted["kind"] != "capture.catalogue.solidworks"
                    or records["execution"]["rule_version"] != INTAKE_RULE
                    or records["execution"]["tool_version"] != plan["source_revision"]
                    or inputs != {"checkpoint": digest(custody)}
                    or set(artifacts) != {"bundle", "report"} or any(
                        artifacts[role] != {key: value for key, value in custody["artifacts"][role].items() if key != "path"}
                        for role in artifacts
                    )):
                raise ValueError("committed checkpoint intake custody does not match the authorized seal")
            expected_inputs = {
                "native.accepted": {"dependency": intake}, "bundle": {"dependency": intake, "artifact": "bundle"},
                "native.report": {"dependency": intake, "artifact": "report"},
            }
            definition = db.execute("SELECT definition FROM jobs WHERE id=?", (decoder,)).fetchone()
            spec = json.loads(definition["definition"]) if definition is not None else {}
            if (decoded is None or decoded["kind"] != "catalogue.decode" or spec.get("inputs") != expected_inputs
                    or spec.get("rule_version") != INTAKE_RULE or spec.get("tool_version") != plan["source_revision"]
                    or spec.get("options") != {"application": "solidworks"} or spec.get("depends_on") != [intake]):
                raise ValueError("committed checkpoint decoder does not bind its accepted input")
            if decoded["state"] == "completed":
                _, decoder_records = completed_result(objects, decoded)
                if decoder_records["execution"]["input_sha256"] != {
                    "native.accepted": accepted["result"], "bundle": artifacts["bundle"]["sha256"],
                    "native.report": artifacts["report"]["sha256"],
                }:
                    raise ValueError("committed checkpoint decode receipt does not bind its accepted artifacts")
            samples[identity] = {"jobs": [accepted, decoded], "native_verified": True, "status": decoded["state"]}
    if not samples:
        return None
    output = Path(output).resolve()
    output.mkdir(parents=True, exist_ok=True)
    descriptor = lock(output / "CheckpointPublication.lock")
    try:
        return snapshot_catalogue(catalogue, plan, pins, output, samples, seal_hash, raw_pin)
    finally:
        os.close(descriptor)


def publish(programme, native_root, pins, checkpoint, output):
    from ApplicationWorkers.ApplicationProtocol import write_record
    from CaptureTools.Catalogue.SolidWorks.DesktopCheckpoints import owned_path
    from Ledger import Ledger
    from Processes import process_start
    from Records import read_record
    from Supervisor import lock

    programme = Path(programme).resolve(strict=True)
    native_root = Path(native_root).resolve(strict=True)
    output = Path(output).resolve()
    catalogue, plan, _, _ = validated_programme(programme, native_root, pins)
    checkpoint_path = owned_path(catalogue, Path(checkpoint).absolute().relative_to(catalogue))
    if output.is_relative_to(catalogue) or output.is_relative_to(native_root) or output.is_relative_to(Path(__file__).resolve().parents[2]):
        raise ValueError("progressive intake output must be outside the live catalogue and source checkouts")
    output.mkdir(parents=True, exist_ok=True)
    descriptor = lock(output / "CheckpointPublication.lock")
    try:
        staging = Path(tempfile.mkdtemp(prefix="Prepared-", dir=output))
        request = {"programme": str(programme), "native_root": str(native_root), "pins": pins,
                   "checkpoint": checkpoint_path.relative_to(catalogue).as_posix()}
        write_record(staging / "Request.json", request)
        started = time.time()
        with subprocess.Popen([sys.executable, "-I", "-B", str(Path(__file__).resolve()), "--prepare", str(staging)],
                              stdout=subprocess.DEVNULL, stderr=subprocess.PIPE) as child:
            identity = process_start(child.pid)
            try:
                _, errors = child.communicate(timeout=180)
            except subprocess.TimeoutExpired:
                child.kill()
                child.communicate()
                raise
            if child.returncode:
                raise ValueError("checkpoint preparation refused: " + errors.decode(errors="replace")[-2000:])
            process = {"pid": child.pid, "process_start": identity, "started_at": started, "ended_at": time.time()}
        prepared = read_record(staging / "Prepared.json")
        samples = {}
        store = catalogue / "Store"
        for row in prepared["cases"]:
            with Ledger(store) as state:
                jobs = publish_case(state, row, prepared, plan, pins, staging, process)
                if jobs is None:
                    continue
                states = [state.status(job)["jobs"][0] for job in jobs]
                samples[row["sample"]] = {"jobs": states, "native_verified": True, "status": states[-1]["state"]}
        if not samples:
            return {"status": "checkpoint_not_admitted", "cases": 0, "catalogue": None}
        return snapshot_catalogue(catalogue, plan, pins, output, samples,
                                  prepared["checkpoint_sha256"], prepared["checkpoint_raw_sha256"])
    finally:
        os.close(descriptor)


if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] != "--prepare":
        raise SystemExit("checkpoint preparation requires its private request folder")
    staging = Path(sys.argv[2]).resolve(strict=True)
    request = json.loads((staging / "Request.json").read_bytes())
    native = Path(request["native_root"]).resolve(strict=True)
    sys.path[:0] = [str(native / "re/automation"), str(native / "src")]
    prepare(request, staging)
