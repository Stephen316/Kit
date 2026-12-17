# SPDX-License-Identifier: MIT
"""One-shot, budgeted dispatch for frozen blind control requests."""
import json
import sqlite3
from contextlib import closing
from hashlib import sha256
from pathlib import Path

from BlindCaptureRequests import Pin, Prepare
from OperationFields import Require
from ProgressCapture import Capture, Guard, Read, ValidateRequest, ValidReport, Worktree
from Records import digest


def Model(path, pin, prepared, training_pins, target):
    Require(Pin(pin), "pinned training model required")
    value = Read(path, pin)
    Require(value.get("freeze") == prepared["freeze"] and value.get("build") == prepared["build"]
            and value.get("training_reports") == training_pins and value.get("publication") is False,
            "training model provenance differs")
    models = value.get("models")
    Require(isinstance(models, list) and models and all(
        m.get("status") == "training_candidate" and m.get("field") == "depth_m"
        and m.get("scalar_name") == "D1" and m.get("build") == prepared["build"]
        and m.get("publication") is False and isinstance(m.get("shape"), list)
        and len(m["shape"]) == 5 and [m["shape"][0],m["shape"][2],m["shape"][3],m["shape"][-1]] == target for m in models),
        "invalid frozen training candidate")
    return value


def Dispatch(profile, prepared, role, model_pin=None):
    Require(role in ("training", "validation"), "unknown blind control role")
    budget = profile.get("capture_budget")
    Require(type(budget) is int and 0 <= budget <= 4 and prepared.get("budget") == budget,
            "invalid fixed capture allowance")
    if budget == 0:
        return dict(status="held", reason="zero capture budget", charged=0)
    directory = Path(profile["directory"]).absolute()
    Require(directory.resolve(strict=True) == directory, "redirected blind owner directory")
    config = Path(profile["config"]).absolute()
    settings = Read(config, profile["sha256"])
    freeze = Read(directory / "Frozen.json")
    Require(Prepare(freeze, prepared["freeze"], prepared["snapshot"], budget) == prepared,
            "prepared requests changed")
    root = Path(settings["capture_root"]).absolute()
    Require(root.resolve(strict=True) == root and settings["capture_revision"] == prepared["revision"],
            "capture source differs from frozen revision")
    Worktree(root, prepared["revision"])
    host = Path(settings["host"]).absolute()
    host_settings = Read(host, settings["host_sha256"])
    Require(host_settings["verification_mode"] == "fresh_process" and host_settings.get("desktop_workers"),
            "native host lacks independent reopen")
    Guard(config, prepared["snapshot"], "family:extrude:boss-base-extrude", "P03")
    allowance = dict(version=1, freeze=prepared["freeze"], revision=prepared["revision"], build=prepared["build"],
                     snapshot=prepared["snapshot"], config=str(config), config_sha256=profile["sha256"],
                     capture_root=str(root), host=str(host), host_sha256=settings["host_sha256"],
                     budget=budget, requests_sha256=digest(prepared["requests"]))
    database = directory / "BlindDispatch.sqlite3"
    Require(not database.is_symlink() and (not database.exists() or database.resolve(strict=True) == database),
            "redirected dispatch ledger")
    with closing(sqlite3.connect(database, timeout=0, isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        try:
            db.execute("CREATE TABLE IF NOT EXISTS allowance (id INTEGER PRIMARY KEY CHECK(id=1), body TEXT NOT NULL)")
            db.execute("CREATE TABLE IF NOT EXISTS calls (role TEXT NOT NULL, slot INTEGER NOT NULL, request TEXT NOT NULL, state TEXT NOT NULL, report TEXT, PRIMARY KEY(role,slot))")
            canonical = json.dumps(allowance, sort_keys=True, separators=(",", ":"), allow_nan=False)
            db.execute("INSERT OR IGNORE INTO allowance VALUES (1,?)", (canonical,))
            Require(db.execute("SELECT body FROM allowance WHERE id=1").fetchone()[0] == canonical,
                    "capture allowance changed")
            rows = db.execute("SELECT role,slot,request,state,report FROM calls ORDER BY role,slot").fetchall()
            Require(all(r[3] == "complete" for r in rows), "charged capture requires owner recovery")
            for previous_role, index, request_pin, _, report_pin in rows:
                Require(previous_role in ("training", "validation") and index in (0,1)
                        and request_pin == digest(prepared["requests"][previous_role][index]) and Pin(report_pin),
                        "dispatch ledger changed")
                report_path = directory / previous_role / str(index) / "Report.json"
                Read(report_path, report_pin)
            if role == "validation":
                pins = [next((r[4] for r in rows if r[0] == "training" and r[1] == i), None) for i in range(2)]
                Require(all(pins), "training controls incomplete")
                Model(directory / "TrainingModel.json", model_pin, prepared, pins, freeze["shape"])
            done = {r[1] for r in rows if r[0] == role}
            remaining = [i for i in range(2) if i not in done]
            if not remaining:
                db.execute("COMMIT")
                return dict(status="complete", role=role, charged=len(rows))
            Require(len(rows) < budget, "capture allowance exhausted")
            index = remaining[0]
            request = prepared["requests"][role][index]
            ValidateRequest(request)
            Guard(config, prepared["snapshot"], "family:extrude:boss-base-extrude", "P03")
            Read(config, profile["sha256"])
            Read(host, settings["host_sha256"])
            Worktree(root, prepared["revision"])
            db.execute("INSERT INTO calls VALUES (?,?,?,'charged',NULL)", (role,index,digest(request)))
            db.execute("COMMIT")
        except BaseException:
            db.execute("ROLLBACK")
            raise
    folder = directory / role / str(index)
    folder.mkdir(parents=True, exist_ok=False)
    Require(folder.resolve(strict=True) == folder, "redirected capture folder")
    Read(config, profile["sha256"])
    Read(host, settings["host_sha256"])
    Guard(config, prepared["snapshot"], "family:extrude:boss-base-extrude", "P03")
    Worktree(root, prepared["revision"])
    report = Capture(config, folder, request)
    from CaptureTools.Catalogue.SolidWorks.ValidateSolid import ValidateSolid
    ValidReport(report, folder, ValidateSolid(request["case"]))
    Require(report["measurements"]["exact_application_build"] == prepared["build"], "native build differs")
    report_path = folder / "Report.json"
    Require(report_path.resolve(strict=True) == report_path, "redirected owner report")
    report_bytes = report_path.read_bytes()
    Require(json.loads(report_bytes) == report, "owner report changed")
    report_pin = sha256(report_bytes).hexdigest()
    with closing(sqlite3.connect(database, timeout=0, isolation_level=None)) as db:
        db.execute("BEGIN IMMEDIATE")
        changed = db.execute("UPDATE calls SET state='complete',report=? WHERE role=? AND slot=? AND state='charged' AND request=?",
                             (report_pin,role,index,digest(request))).rowcount
        Require(changed == 1, "dispatch charge changed")
        db.execute("COMMIT")
    return dict(status="captured", role=role, slot=index, report_sha256=report_pin, charged=len(rows)+1)



def FreezeTraining(profile, prepared, exposed):
    from BlindControlResume import ReadRole
    budget = profile.get("capture_budget")
    Require(type(budget) is int and 0 < budget <= 4 and prepared.get("budget") == budget,
            "training freeze requires active fixed allowance")
    directory = Path(profile["directory"]).absolute()
    Require(directory.resolve(strict=True) == directory, "redirected blind owner directory")
    config = Path(profile["config"]).absolute()
    settings = Read(config, profile["sha256"])
    frozen = Read(directory / "Frozen.json")
    Require(Prepare(frozen, prepared["freeze"], prepared["snapshot"], budget) == prepared,
            "prepared requests changed")
    database = directory / "BlindDispatch.sqlite3"
    Require(database.resolve(strict=True) == database, "redirected dispatch ledger")
    with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True)) as db:
        rows = db.execute("SELECT slot,report FROM calls WHERE role='training' AND state='complete' ORDER BY slot").fetchall()
    Require(len(rows) == 2 and [r[0] for r in rows] == [0,1] and all(Pin(r[1]) for r in rows),
            "training controls incomplete")
    pins = [r[1] for r in rows]
    training = ReadRole(frozen, prepared["freeze"], "training", directory, config.parent / "ProgressCapture",
                        prepared["snapshot"], settings["host_sha256"], {"training":pins})
    Require(len(training) == 2 and all(set(e["tokens"]).issubset(exposed) for e in training)
            and set(training[0]["tokens"]).isdisjoint(training[1]["tokens"]),
            "training evidence is not exposed and disjoint")
    shapes = []
    for observation in training[0]["observations"]:
        shape = observation["shape"]
        if [shape[0],shape[2],shape[3],shape[-1]] == frozen["shape"] and shape not in shapes:
            shapes.append(shape)
    models = []
    for shape in shapes:
        selected = [[o for o in case["observations"] if o["shape"] == shape] for case in training]
        if any(len({o["depth_m"] for o in rows}) < 2 for rows in selected):
            continue
        if len({o["depth_m"] for rows in selected for o in rows}) < 3:
            continue
        models.append(dict(status="training_candidate", field="depth_m", scalar_name="D1", shape=shape,
                           build=prepared["build"], publication=False))
    Require(models, "no target-shaped candidate in independent training evidence")
    result = dict(freeze=prepared["freeze"], build=prepared["build"], training_reports=pins,
                  models=models, publication=False)
    encoded = json.dumps(result, sort_keys=True, indent=2, allow_nan=False) + "\n"
    path = directory / "TrainingModel.json"
    Require(not path.is_symlink(), "redirected training model")
    try:
        with path.open("x", encoding="utf-8", newline="\n") as stream:
            stream.write(encoded)
    except FileExistsError:
        Require(path.resolve(strict=True) == path and path.read_text(encoding="utf-8") == encoded,
                "frozen training model changed")
    return dict(model_sha256=sha256(encoded.encode("utf-8")).hexdigest(), model=result)


