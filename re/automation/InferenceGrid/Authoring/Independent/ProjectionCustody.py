# SPDX-License-Identifier: MIT
"""Bind a private projection comparison to one completed controller session."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import sqlite3

from StageProjection import projection_sources, schedule
from RegistryQualification import Digest, Load, Require
from InferenceGrid.Authoring.ReplayRetained import Object, Result, ReadBundle
from InferenceSession import check_session
from Records import digest


def completed(controller, completion, job):
    path = controller / "ledger.sqlite3"
    Require(path.resolve(strict=True) == path, "redirected controller")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        row, = db.execute("SELECT * FROM jobs")
        attempt, = db.execute("SELECT * FROM attempts")
    Require(row["generation"] == attempt["generation"] == attempt["number"] == 1
            and attempt["job_id"] == job["id"] and attempt["ended"] is not None
            and attempt["receipt"] == row["receipt"] and attempt["fingerprint"] == row["fingerprint"]
            and row["id"] == job["id"] == completion["id"] and row["state"] == "completed"
            and row["attempts"] == 1 and row["definition_hash"] == digest(job)
            and digest(json.loads(row["definition"])) == digest(job)
            and digest(json.loads(row["snapshot"])) == completion["fingerprint"]
            and all(row[k] == completion[k] for k in ("receipt","result","fingerprint","generation")),
            "completed projection job changed")


def transport(controller, completion, plan):
    job, payload = plan["job"], plan["payload"]
    completed(controller, completion, job)
    result = Result(controller, completion, job["kind"])
    receipt = json.loads(Object(controller, completion["receipt"]))
    snapshot = json.loads(Object(controller, completion["fingerprint"]))
    pin = digest(payload)
    Require(receipt["receipt_version"] == 1 and receipt["attempt"] == 1
            and all(receipt[k] == job[k] for k in ("tool_version", "rule_version"))
            and digest(receipt["snapshot"]) == digest(snapshot) == completion["fingerprint"]
            and digest(json.loads(Object(controller, digest(job)))) == digest(job)
            and digest(json.loads(Object(controller, pin))) == pin == job["options"]["cases_sha256"],
            "controller receipt or inputs differ")
    _, execution = check_session(dict(session_version=1, job=job, fingerprint=completion["fingerprint"],
        dependencies={}, inputs={"cases": dict(binding=job["inputs"]["cases"], sha256=pin, path="inputs/" + pin)},
        work="work", result="result.json"))
    runner = result["receipt"]
    records = result["result"]["records"]
    Require(result["session_version"] == runner["receipt_version"] == runner["attempt"] == 1
            and runner["kind"] == job["kind"] and type(runner["exit_status"]) is int
            and runner["exit_status"] == 0 and runner["orphan"] is False
            and runner["signal"] is None and runner["stop_reason"] is None and result["error"] is None
            and records["application"] == "solidworks" and records["execution"] == execution
            and result["output_artifacts_version"] == 1
            and result["output_artifacts"] == result["result"]["artifacts"], "capture execution differs")
    session = runner["session"]
    Require(isinstance(session, str) and session and Path(session).name == session
            and session not in (".", "..") and ":" not in session, "invalid native session")
    return session, records, result["output_artifacts"]


def artifact(controller, descriptor):
    data = Object(controller, descriptor["sha256"], 256 * 1024 * 1024)
    Require(len(data) == descriptor["size_bytes"], "controller artifact size differs")
    return data


def batch_cases(controller, directory, samples, records, artifacts):
    roles = {f"bundle.{i}" for i in range(len(samples))}
    Require(set(records["cases"]) == {s["sample"] for s in samples}
            and set(records["bundles"]) == roles and set(artifacts) == roles | {"report"},
            "controller case or bundle roster differs")
    reports = json.loads(artifact(controller, artifacts["report"]))["cases"]
    Require(len(reports) == len(samples), "incomplete native report")
    paths, items = [], {}
    for i, (sample, report) in enumerate(zip(samples, reports, strict=True)):
        proof = records["cases"][sample["sample"]]
        role = f"bundle.{i}"
        case = sample["case"]
        name = case["recipe"]
        Require(proof.get("native_verified") is True and "native_rejection" not in report and "native_rejection" not in proof
                and proof["verification_mode"] == "fresh_process" and proof["bundle_artifact"] == role
                and proof["archives"] == records["bundles"][role]
                and Digest(proof["case"]) == Digest(case) == Digest(report["case"]),
                "missing or rejected capture: " + name)
        config = sha256((json.dumps(case, sort_keys=True, allow_nan=False) + "\n").encode()).hexdigest()
        folder = directory / ("Case" + config[:16])
        paths.append(dict(configuration=str(folder / "ConfiguredCase.json"), output=str(folder)))
        Require(config == report["configuration_sha256"], "case configuration differs")
        core = {k: v for k, v in report.items() if k != "native_batch"}
        items[name] = dict(case_directory=str(folder), configuration_sha256=config,
                           verified_digest=Digest(core), role=role)
    manifest = directory / "BatchManifest.json"
    expected = dict(schema=1, cases=paths)
    batch_pin = sha256((json.dumps(expected, sort_keys=True) + "\n").encode()).hexdigest()
    batch = dict(case_count=len(samples), directory=str(directory), manifest_sha256=batch_pin)
    Require(Load(manifest, batch_pin) == expected and all(r["native_batch"] == batch for r in reports),
            "native batch manifest differs")
    return items


def interrupted(controller, completion, plan, store, identities):
    job = plan["job"]
    receipt = json.loads(Object(controller, completion["receipt"]))
    path = controller / "ledger.sqlite3"
    Require(path.resolve(strict=True) == path, "redirected controller")
    with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
        db.row_factory = sqlite3.Row
        row, = db.execute("SELECT * FROM jobs")
        attempt, = db.execute("SELECT * FROM attempts")
    Require(row["state"] in ("failed", "rejected") and row["active_attempt"] is None
            and all(row[k] == completion[k] for k in ("id", "state", "attempts", "receipt", "result", "fingerprint", "generation"))
            and receipt["receipt_version"] == 1 and receipt["snapshot"]["definition_hash"] == digest(job)
            and row["id"] == job["id"] == receipt["job_id"] == attempt["job_id"]
            and row["generation"] == receipt["generation"] == attempt["generation"] == 1
            and row["attempts"] == receipt["attempt"] == attempt["number"] == 1
            and row["receipt"] == attempt["receipt"] and receipt["execution_id"] == attempt["id"]
            and attempt["ended"] is not None and receipt["outcome"] == attempt["outcome"]
            and receipt["outcome"] in ("expired", "retry", "rejected") and receipt["result_sha256"] == row["result"]
            and digest(json.loads(row["definition"])) == row["definition_hash"] == digest(job)
            and digest(json.loads(row["snapshot"])) == digest(receipt["snapshot"]) == row["fingerprint"]
            == attempt["fingerprint"] == receipt["fingerprint"], "unverified terminal projection attempt")
    tokens, issues = set(), []
    exclude_attempt(controller, row, plan, identities, tokens, issues)
    retire(store, tokens, issues, "interrupted projection, unverified saves only")


def exclude_attempt(controller, row, plan, identities, tokens, issues, session=None):
    attempts = controller.parent / "NativeAttempts"
    Require(attempts.resolve(strict=True) == attempts, "redirected attempt archive")
    folder, = attempts.iterdir()
    Require(session is None or folder.name == session, "projection attempt session differs")
    binding = folder / "Attempt.json"
    expected = dict(session=folder.name, fingerprint=row["fingerprint"], generation=row["generation"],
                    attempt=1, job_sha256=digest(plan["job"]), cases_sha256=digest(plan["payload"]))
    Require(binding.resolve(strict=True) == binding and digest(Load(binding)) == digest(expected),
            "interrupted projection session differs")
    directory = folder / "Capture"
    paths, saves = [], []
    for sample in plan["payload"]["samples"]:
        case = sample["case"]
        pin = sha256((json.dumps(case, sort_keys=True, allow_nan=False) + "\n").encode()).hexdigest()
        root = directory / ("Case" + pin[:16])
        config = root / "ConfiguredCase.json"
        Require(config.resolve(strict=True) == config and Load(config, pin) == case, "interrupted case differs")
        paths.append(dict(configuration=str(config), output=str(root)))
        name = case["recipe"]
        saves.extend(root / name / f"{name}-solidworks-baseline-{suffix}.SLDPRT" for suffix in ("a", "b"))
    manifest = directory / "BatchManifest.json"
    pin = sha256((json.dumps(dict(schema=1, cases=paths), sort_keys=True) + "\n").encode()).hexdigest()
    Require(manifest.resolve(strict=True) == manifest, "redirected interrupted manifest")
    Load(manifest, pin)
    from NativeAcceptance.Records import ReadBytes
    for file in saves:
        try:
            if not file.exists() and not file.is_symlink():
                continue
            Require(file.resolve(strict=True) == file, "redirected interrupted save")
            exclude_save(ReadBytes(file, 64 * 1024 * 1024), tokens, identities)
        except Exception as error:
            issues.append(file.name + ": " + str(error))



def exclude_save(data, tokens, identities):
    token = "archive:" + sha256(data).hexdigest()
    if token in tokens:
        return
    tokens.add(token)
    tokens.update(identities([data], set()))


def retire(store, tokens, issues, reason):
    Require(not store.Reserve("projection-retired", sorted(tokens), "training", all_or_none=True),
            "private exclusion owner differs")
    detail = " | ".join(issues) if issues else f"{len(tokens)} exclusion identities retained"
    raise ValueError(reason + ": " + detail)


def retire_rejected(controller, completion, session, plan, records, artifacts, store, identities):
    samples = plan["payload"]["samples"]
    tokens, issues = set(), []
    for i, sample in enumerate(samples):
        role = f"bundle.{i}"
        if role not in artifacts:
            if "native_rejection" not in records["cases"].get(sample["sample"], {}):
                issues.append(role + " missing")
            continue
        try:
            proof = records["cases"][sample["sample"]]
            Require(Digest(proof["case"]) == Digest(sample["case"]) and proof["bundle_artifact"] == role
                    and proof["archives"] == records["bundles"][role], "unbound private bundle")
            saves = ReadBundle(artifact(controller, artifacts[role]), proof["archives"])
        except Exception as error:
            issues.append(role + ": " + str(error))
            continue
        for data in saves.values():
            try:
                exclude_save(data, tokens, identities)
            except Exception as error:
                issues.append(role + ": " + str(error))
    try:
        exclude_attempt(controller, completion, plan, identities, tokens, issues, session)
    except (OSError, ValueError, KeyError, TypeError) as error:
        issues.append("unverified attempt files: " + str(error))
    retire(store, tokens, issues, "rejected private capture, retain original evidence")


def read_cohort(owner, capture, record, recipes, store, verify, identities):
    admission, completion = owner["admission"], owner["completion"]
    run = Path(admission["run"])
    Require(run.resolve(strict=True) == run and Path(admission["capture_root"]) == capture,
            "private capture path differs")
    controller = run / "Store"
    snapshot = json.loads(Object(controller, completion["fingerprint"]))
    payload = json.loads(Object(controller, snapshot["inputs"]["cases"]["sha256"]))
    plan = schedule(admission, record, recipes, [s["case"] for s in payload["samples"]], Load(run / "SolidWorksHost.json"))
    store.CheckOwner("projection-job", [admission["baseline"]], digest(plan["job"]))
    if completion.get("state") not in ("failed", "rejected"):
        store.CheckOwner("projection-launch", [admission["baseline"]], completion["fingerprint"])
    if completion.get("state") in ("failed", "rejected"):
        projection_sources(capture, admission["capture_revision"], record)
        interrupted(controller, completion, plan, store, identities)
    session, records, artifacts = transport(controller, completion, plan)
    if any("native_rejection" in proof for proof in records["cases"].values()):
        Require(records["source_pins"] == projection_sources(capture, admission["capture_revision"], record),
                "capture sources differ")
        retire_rejected(controller, completion, session, plan, records, artifacts, store, identities)
    directory = run / "NativeAttempts" / session / "Capture"
    items = batch_cases(controller, directory, plan["payload"]["samples"], records, artifacts)
    cohort = {}
    for name, item in items.items():
        Require(records["source_pins"] == projection_sources(capture, admission["capture_revision"], record),
                "capture sources differ")
        report, saves = verify(capture, name, item, record["programs"][name])
        role = item["role"]
        Require(ReadBundle(artifact(controller, artifacts[role]), records["bundles"][role]) == saves,
                "controller archives differ from verified saves")
        cohort[name] = report, saves
    return cohort, plan["job"], digest(records["source_pins"])
