# SPDX-License-Identifier: MIT
"""Own one frozen P04 validation pair and its fixed capture allowance."""
from contextlib import closing, contextmanager
from hashlib import sha256
import json
from pathlib import Path
import sqlite3
import stat
import subprocess

from ConditionalChallenge import CutTokens
from NativeAcceptance.Records import ReadBytes, WriteJson
from OperationFields import Require
from P04CaptureRequest import BuildP04Request, FEATURE
from ProgressCapture import Capture, CaseKey, Guard, Read, ValidReport
from QualifiedRead import CheckFrozen, LoadProof, ROOT
from QualifyCut import QualifyCutPair, ReplayCapturePlans


SCOPE = ("baseline", "snapshot", "capture_revision", "contract", "registry_admission",
         "reference_revision", "reference_sha256")


def Serialize(value):
    return (json.dumps(value, sort_keys=True, allow_nan=False) + "\n").encode()


def ClaimName(case):
    return sha256(json.dumps(CaseKey(case), sort_keys=True).encode()).hexdigest() + ".json"


@contextmanager
def Transaction(db):
    db.execute("BEGIN IMMEDIATE")
    try:
        yield
    except BaseException:
        db.execute("ROLLBACK")
        raise
    else:
        db.execute("COMMIT")


def ReadFreeze(db):
    row = db.execute("SELECT payload, hash FROM frozen WHERE id=1").fetchone()
    if row is None:
        return None
    raw, pin = row
    Require(sha256(raw).hexdigest() == pin, "conditional cut ownership freeze changed")
    return json.loads(raw)


def LoadScope(proposal, config, settings, registry):
    baseline = LoadProof(registry, proposal["baseline"], "P04")
    CheckFrozen(baseline)
    status = config.parent / "Status.json"
    frozen = ReadBytes(status)
    state = json.loads(frozen)
    reference = json.loads(ReadBytes(ROOT / "re/automation/Acceptance/MeasuredSource/ConditionalCut.json"))
    Require(config.parent == Path(baseline["supervisor"]).parent
            and sha256(frozen).hexdigest() == proposal["snapshot"] == baseline["registry"]["snapshot"]
            and state["source_pin"] == proposal["capture_revision"]
            and baseline["fields"]["P04"] == ["cut_depth_mm@BlindCut"]
            and proposal["contract"] == "conditional-cut" and proposal["registry_admission"] is False
            and proposal["reference_revision"] == reference["revision"]
            and proposal["reference_sha256"] == reference["sha256"], "conditional cut validation scope changed")
    roots = {(Path(state["source_root"]).resolve(strict=True), state["source_pin"]),
             (Path(settings["capture_root"]).resolve(strict=True), settings["capture_revision"])}
    ReplayCapturePlans(proposal, state, roots)
    return state


def CaseExclusions(config, state, registry, own_names):
    exclusions = {token for token, in registry.execute("SELECT DISTINCT token FROM exposure")}
    for path in (config.parent / "ProgressCapture").glob("*.json"):
        claim = Read(path)
        case = claim["normalized"]
        if case["recipe"] == "P04" and path.name not in own_names:
            exclusions.update(CutTokens(case))
    for cohort in state["cohorts"]:
        raw = ReadBytes(Path(cohort["run"]) / "AuthoringPlan.json")
        Require(sha256(raw).hexdigest() == cohort["hashes"]["AuthoringPlan.json"], "changed cut cohort")
        for sample in json.loads(raw)["samples"].values():
            if sample["application"] == "solidworks" and sample["case"]["recipe"] == "P04":
                exclusions.update(CutTokens(sample["case"]))
    return exclusions


def StoreFreeze(db, current, proposal, config, settings, registry, budget, build, config_sha256):
    if current is None:
        Require(isinstance(proposal, dict) and len(proposal["cases"]) == 2, "one conditional validation pair is required")
        proposal = {key: proposal[key] for key in (*SCOPE, "cases")}
    else:
        if proposal is not None:
            Require(all(proposal[k] == current["proposal"][k] for k in SCOPE), "different conditional cut validation scope")
        proposal = current["proposal"]
    state = LoadScope(proposal, config, settings, registry)
    requests = [BuildP04Request(candidate, proposal["snapshot"]) for candidate in proposal["cases"]]
    record = dict(version=1, role="validation", budget=budget, build=build, config=config_sha256,
                  host=settings["host_sha256"], capture_revision=settings["capture_revision"],
                  proposal=proposal, requests=requests)
    if current is not None:
        Require(current == record, "conditional cut ownership, allowance or case pins changed")
    tokens = [CutTokens(request["case"]) for request in requests]
    names = [ClaimName(request["case"]) for request in requests]
    Require(len(set(names)) == 2 and tokens[0].isdisjoint(tokens[1])
            and all(tokens[i] == set(case["tokens"]) for i, case in enumerate(proposal["cases"])),
            "conditional cut validation cases overlap or changed")
    attempted = {slot for slot, in db.execute("SELECT slot FROM attempts")}
    Require(attempted == set(range(len(attempted))) and len(attempted) <= budget, "invalid cut allowance ledger")
    own = {names[slot] for slot in attempted}
    exclusions = CaseExclusions(config, state, registry, own)
    Require(exclusions.isdisjoint(tokens[0] | tokens[1]), "frozen cut pair overlaps prior exposure or ownership")
    if current is None:
        raw = Serialize(record)
        db.execute("INSERT INTO frozen VALUES (1, ?, ?)", (raw, sha256(raw).hexdigest()))
    return record, state


def Seal(config, directory, request, settings):
    name = ClaimName(request["case"])
    claim_path = config.parent / "ProgressCapture" / name
    report_path = directory / "Report.json"
    if not claim_path.exists():
        Require(not report_path.exists(), "cut report lacks its native owner claim")
        return None
    claim = Read(claim_path)
    Require(Path(claim["folder"]) == directory and claim["request"] == request
            and claim["case"] == request["case"] == claim["normalized"]
            and claim["revision"] == settings["capture_revision"] and claim["host_sha256"] == settings["host_sha256"],
            "cut slot has a different native owner claim")
    if not report_path.exists():
        return None
    raw = ReadBytes(report_path)
    report = ValidReport(json.loads(raw), directory, request["case"])
    Require(report["measurements"]["configured_case"] == request["case"]
            and dict(Read(directory / "Admission.json"), folder=str(directory)) == claim
            and Read(directory / "ProgressCaptureRequest.json") == request
            and Read(claim_path) == claim and ReadBytes(report_path) == raw, "cut seal changed")
    return sha256(raw).hexdigest()


def OpenOwner(path):
    for suffix in ("", "-journal", "-wal", "-shm"):
        entry = path.with_name(path.name + suffix)
        try:
            attributes = entry.lstat()
        except FileNotFoundError:
            continue
        Require(stat.S_ISREG(attributes.st_mode) and attributes.st_nlink == 1
                and not (getattr(attributes, "st_file_attributes", 0) & 0x400), "redirected conditional cut ledger")
    return sqlite3.connect(path, isolation_level=None, timeout=10)


def Run(profile, proposal, registry_path, *, build, dispatch=False):
    """Advance a frozen validation pair, at most one owner request per call."""
    budget = profile["capture_budget"]
    Require(type(budget) is int and 0 <= budget <= 2 and type(dispatch) is bool
            and isinstance(build, str) and build and build.strip() == build, "invalid fixed conditional cut allowance or build")
    result = dict(status="held", capture_authorized=False, scalar_status="held", registry_admission=False)
    directory = Path(profile["directory"])
    Require(directory.is_absolute() and directory.resolve() == directory, "redirected conditional cut owner directory")
    directory.mkdir(parents=True, exist_ok=True)
    config = Path(profile["config"]).resolve(strict=True)
    config_pin = profile["sha256"]
    settings = Read(config, config_pin)
    host = Path(settings["host"]).resolve(strict=True)
    host_record = Read(host, settings["host_sha256"])
    Require(host_record["verification_mode"] == "fresh_process" and host_record.get("desktop_workers"),
            "cut host is not an independent desktop oracle")
    registry_path = Path(registry_path).resolve(strict=True)
    path = directory / "ConditionalCut.sqlite3"
    Require(path != registry_path, "conditional cut ownership cannot write to exposure registry")
    slot = None
    charged = False
    with closing(sqlite3.connect(registry_path.as_uri() + "?mode=ro", uri=True, isolation_level=None)) as registry, closing(OpenOwner(path)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS frozen (id INTEGER PRIMARY KEY CHECK (id=1), payload BLOB NOT NULL, hash TEXT NOT NULL)")
        db.execute("CREATE TABLE IF NOT EXISTS attempts (slot INTEGER PRIMARY KEY CHECK (slot IN (0, 1)), "
                   "request TEXT NOT NULL, status TEXT NOT NULL, report TEXT, reason TEXT)")
        try:
            version = registry.execute("pragma data_version").fetchone()
            with Transaction(db):
                current = ReadFreeze(db)
                frozen, state = StoreFreeze(db, current, proposal, config, settings, registry, budget, build, config_pin)
                Require(Read(config, config_pin) == settings and Read(config.parent / "Status.json", frozen["proposal"]["snapshot"]) == state
                        and registry.execute("pragma data_version").fetchone() == version, "conditional cut inputs changed")
                plan = directory / "FrozenProposal.json"
                expected = Serialize(frozen["proposal"])
                if not plan.exists():
                    WriteJson(plan, frozen["proposal"])
                Require(ReadBytes(plan) == expected, "frozen cut proposal bytes changed")
                plan_pin = sha256(expected).hexdigest()
                result["freeze"] = dict(path=str(plan), sha256=plan_pin, role=frozen["role"], budget=budget)
                outputs = []
                for index, request in enumerate(frozen["requests"]):
                    claim = ClaimName(request["case"])
                    receipt = db.execute("SELECT request,status,report,reason FROM attempts WHERE slot=?", (index,)).fetchone()
                    if receipt is None:
                        if slot is None:
                            slot = index
                        continue
                    Require(receipt[0] == claim, "cut allowance was charged to another case")
                    owner_dir = directory / str(index)
                    pin = Seal(config, owner_dir, request, settings)
                    if pin is None:
                        reason = receipt[3] or "attempted cut awaits owner recovery or a sealed report"
                        return dict(result, reason=reason, attempted=index)
                    Require(receipt[2] is None or receipt[2] == pin, "sealed cut report changed")
                    db.execute("UPDATE attempts SET status='complete',report=?,reason=NULL WHERE slot=?", (pin, index))
                    outputs.append(pin)
                if slot is not None:
                    calls = db.execute("SELECT count(*) FROM attempts").fetchone()[0]
                    if not dispatch or calls >= budget:
                        return dict(result, reason="conditional cut validation pair awaits owner allowance", attempts=calls)
                    request = frozen["requests"][slot]
                    owner_dir = directory / str(slot)
                    Guard(config, request["snapshot"], FEATURE, "P04")
                    Require(not owner_dir.exists() and not (config.parent / "ProgressCapture" / ClaimName(request["case"])).exists()
                            and registry.execute("pragma data_version").fetchone() == version,
                            "conditional cut attempt or exposure changed before dispatch")
                    db.execute("INSERT INTO attempts VALUES (?, ?, 'started', NULL, NULL)",
                               (slot, ClaimName(request["case"])))
            if slot is None:
                qualification = QualifyCutPair(plan, plan_pin, config, config_pin, registry, build=build)
                Require(qualification["report_sha256"] == outputs, "conditional cut verification used different seals")
                return dict(qualification, capture_authorized=False, freeze=result["freeze"])
            charged = True
            owner_dir.mkdir()
            Require(Read(config, config_pin) == settings and Read(host, settings["host_sha256"]) == host_record
                    and registry.execute("pragma data_version").fetchone() == version,
                    "conditional cut inputs changed before dispatch")
            Guard(config, request["snapshot"], FEATURE, "P04")
            Capture(config, owner_dir, request)
            pin = Seal(config, owner_dir, request, settings)
            Require(pin is not None, "cut owner returned without a sealed report")
            changed = db.execute("UPDATE attempts SET status='complete',report=?,reason=NULL "
                                 "WHERE slot=? AND (report IS NULL OR report=?)", (pin, slot, pin))
            Require(changed.rowcount == 1, "conflicting cut completion report")
            return dict(result, status="progress", slot=slot, report_sha256=pin)
        except (ValueError, KeyError, TypeError, OSError, sqlite3.Error, subprocess.SubprocessError) as error:
            if charged:
                db.execute("UPDATE attempts SET status='failed',reason=? WHERE slot=? AND status='started'",
                           (str(error)[:300], slot))
            return dict(result, reason=str(error)[:300])
