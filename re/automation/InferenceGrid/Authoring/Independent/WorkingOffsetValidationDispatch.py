# SPDX-License-Identifier: MIT
"""Submit frozen offset holdouts through the pinned native capture owner."""

from contextlib import ExitStack, closing
from hashlib import sha256
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

from ConditionalCutCycle import ClaimName, OpenOwner, Serialize, Transaction
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from ProgressCapture import Admit, Read
from Records import digest
from TangentFixtureDispatch import Canonical, WriteNew
from WorkingOffsetChallenge import ERRORS
from WorkingOffsetComparison import LoadReport
from WorkingOffsetDispatch import CheckNative, Watch
from WorkingOffsetQualification import ARTIFACT, COMPARISON, MATRIX, PLAN, PLAN_PIN, PROPOSAL, Attach as Qualify, HoldoutRequest
from WorkingTangentDispatch import CapturePinned, Present


ALLOWANCE = "OffsetValidationAllowance.json"
LEDGER = "OffsetValidationAttempts.sqlite3"
SLOTS = range(len(MATRIX))
LABEL = "offset validation"


def Policy(learning, profile):
    guard = learning["extrusion_owner"]
    config = Canonical(profile["config"])
    Require(config == Canonical(guard["config"]) and profile["sha256"] == guard["sha256"],
            "offset validation owner does not share the working guard")
    settings = Read(config, profile["sha256"])
    Require(type(profile["capture_budget"]) is int and profile["capture_budget"] == len(SLOTS)
            and type(settings.get("offset_validation_capture_budget")) is int
            and settings["offset_validation_capture_budget"] == len(SLOTS),
            "offset validation requires a fixed three-case guard allowance")
    directory = Canonical(profile["directory"])
    discovery = learning.get("offset_switch_owner", {})
    reserved = {Path(p["directory"]).absolute() for p in (guard, discovery) if p.get("directory")}
    Require(directory == Canonical(settings["offset_validation_owner_directory"]) and directory.is_dir()
            and directory not in reserved, "offset validation allowance directory differs from the guard owner")
    policy = dict(version=1, config=str(config), config_sha256=profile["sha256"], directory=str(directory),
                  budget=len(SLOTS), baseline=learning["baseline"], build=learning["build"])
    return directory, config, settings, policy


def Discovery(run, summary, *, comparison=COMPARISON, challenge=PROPOSAL, label="offset"):
    path = run / comparison
    if not Present(path):
        return None
    raw = ReadBytes(path, 16 * 1024 * 1024)
    pin = sha256(raw).hexdigest()
    if summary and summary["status"] == "compared":
        Require(summary["sha256"] == pin, f"{label} discovery receipt changed before validation dispatch")
    if json.loads(raw)["status"] != "compared":
        return None
    proposal = run / challenge
    original = ReadBytes(proposal, 1024 * 1024).decode("utf-8") if Present(proposal) else None
    return dict(raw=raw.decode("utf-8"), sha256=pin, proposal=original)


def CheckQualification(learning, run, save, digest_file, discovery, *, qualify=Qualify, comparison=COMPARISON,
                       challenge=PROPOSAL, artifact=ARTIFACT, label="offset"):
    raw = discovery["raw"].encode("utf-8")
    Require(sha256(raw).hexdigest() == discovery["sha256"], f"frozen {label} discovery changed")
    with TemporaryDirectory(prefix=artifact.removesuffix(".json") + "-", dir=run.parent) as temp:
        staging = Path(temp)
        WriteNew(staging / comparison, raw)
        if discovery["proposal"] is not None:
            WriteNew(staging / challenge, discovery["proposal"].encode("utf-8"))
        summary = qualify(learning, dict(status="compared", sha256=discovery["sha256"]), staging, save, digest_file)
        Require("sha256" in summary, summary["reason"])
        proof = ReadBytes(staging / artifact, 16 * 1024 * 1024)
        Require(sha256(proof).hexdigest() == summary["sha256"], f"{label} qualification receipt changed")
        return summary, json.loads(proof)


def Publish(run, save, digest_file, summary, full, dispatch, *, artifact=ARTIFACT, label="offset"):
    path = run / artifact
    prior = json.loads(ReadBytes(path)) if Present(path) else None
    if prior and prior.get("reports"):
        Require(prior == full, f"sealed {label} qualification changed")
    elif prior != full:
        save(path, full)
    return dict(summary, sha256=digest_file(path), dispatch=dispatch)


def FrozenPlan(qualification, run, config, settings, policy, *, folder="OffsetValidation", filename=PLAN,
               marker=PLAN_PIN, holdout=HoldoutRequest, label=LABEL):
    scope = qualification["scope"]
    Require(scope["config"] == policy["config_sha256"] and scope["capture_revision"] == settings["capture_revision"]
            and scope["baseline"] == policy["baseline"] and scope["build"] == policy["build"],
            f"{label} scope differs from the fixed allowance")
    identity = digest(scope)
    path = Canonical(qualification["plan"]["path"])
    expected = run.parent.parent / "Rules" / folder / identity / filename
    pin = qualification["plan"]["sha256"]
    Require(path == expected.absolute() and Read(path.with_name(marker)) == dict(scope=identity, plan_sha256=pin),
            f"{label} reservation does not belong to this working home")
    plan = Read(path, pin)
    Require(plan["scope"] == scope and len(plan["cases"]) == len(SLOTS), f"{label} plan changed")
    ctx = SimpleNamespace(config=settings, guard=config.parent, snapshot=scope["snapshot"])
    requests = [holdout(plan, slot, ctx) for slot in SLOTS]
    Require(len({ClaimName(normal) for _, normal in requests}) == len(SLOTS), f"{label} cases share a native claim")
    return requests


def Initialize(directory, allowance, *, marker=ALLOWANCE, ledger=LEDGER, label=LABEL):
    Require(not any(directory.iterdir()), f"{label} allowance requires an empty owner directory")
    raw = Serialize(allowance)
    WriteNew(directory / marker, raw)
    with closing(OpenOwner(directory / ledger)) as db, Transaction(db):
        db.execute("CREATE TABLE allowance (pin TEXT NOT NULL)")
        db.execute("INSERT INTO allowance VALUES (?)", (sha256(raw).hexdigest(),))
        db.execute("CREATE TABLE calls (slot INTEGER PRIMARY KEY CHECK (slot BETWEEN 0 AND 2), request TEXT NOT NULL, report TEXT)")


def CheckSlots(db, directory, config, settings, qualification, requests, *, label=LABEL):
    attempts = db.execute("SELECT slot, request, report FROM calls ORDER BY slot").fetchall()
    Require([row[0] for row in attempts] == list(SLOTS)[:len(attempts)], f"invalid {label} allowance roster")
    reports = qualification.get("reports")
    controls = qualification.get("controls")
    Require((reports is not None and len(reports) == len(SLOTS)) or
            (controls is not None and [c["slot"] for c in controls] == list(SLOTS)),
            f"{label} did not check all holdouts")
    sealed = []
    for slot, (request, normal) in enumerate(requests):
        claim = config.parent / "ProgressCapture" / ClaimName(normal)
        folder = directory / str(slot)
        ready = controls[slot]["status"] if controls is not None else "sealed"
        if slot >= len(attempts):
            Require(not Present(folder) and not Present(claim) and ready not in ("sealed", "awaiting_report"),
                    f"{label} case has no matching allowance charge")
            if ready == "native_ready":
                Require(controls[slot]["request"] == request, f"{label} request changed before dispatch")
            continue
        _, body, prior = attempts[slot]
        Require(body == Serialize(request), f"{label} charge belongs to another request")
        if Present(claim):
            expected = Admit(request["case"], request, normal, settings["capture_revision"], settings["host_sha256"])
            Require(Canonical(folder) == folder and Read(claim) == dict(expected, folder=str(folder))
                    and Read(folder / "ProgressCaptureRequest.json") == request and Read(folder / "Admission.json") == expected,
                    f"{label} native claim is outside its charged slot")
        if ready != "sealed":
            Require(prior is None and (not Present(folder / "Report.json") or Present(claim)),
                    f"previously sealed {label} report is missing")
            Require(slot + 1 == len(attempts), f"{label} allowance advanced past an unsealed control")
            continue
        Require(Present(claim), f"{label} report lacks its charged native claim")
        path = folder / "Report.json"
        pin = sha256(ReadBytes(path, 16 * 1024 * 1024)).hexdigest()
        Require((prior is None or prior == pin) and (reports is None or reports[slot] == pin),
                f"sealed {label} report changed")
        if prior is None and reports is None:
            pins = {}
            ctx = SimpleNamespace(guard=config.parent, config=settings)
            found_claim, proof, _ = LoadReport(ctx, request, normal, pins, label=label)
            Require(found_claim == claim and proof == path and pins[proof] == pin, f"partial {label} seal changed")
        sealed.append(pin)
    return attempts, sealed


def Advance(learning, run, save, digest_file, directory, config, settings, policy, discovery, launch, *, adapter=None):
    adapter = adapter or sys.modules[__name__]
    label = adapter.LABEL
    marker = directory / adapter.ALLOWANCE
    ledger = directory / adapter.LEDGER
    if not Present(marker) and not Present(ledger):
        Require(launch and discovery is not None, f"{label} awaits a successful sealed discovery before capture")
        with ExitStack() as stack:
            recheck = adapter.Watch(stack, learning, run, config, settings)
            summary, qualification = adapter.CheckQualification(learning, run, save, digest_file, discovery)
            if "plan" not in qualification:
                return adapter.Publish(run, save, digest_file, summary, qualification, dict(status="held", reason=qualification["reason"]))
            rows = qualification.get("controls") or []
            Require([row["slot"] for row in rows] == list(SLOTS) and all(row["status"] == "native_ready" for row in rows),
                    f"{label} requires three unattempted admitted holdouts")
            adapter.FrozenPlan(qualification, run, config, settings, policy)
            adapter.CheckNative(config, policy, settings, qualification["scope"]["snapshot"])
            recheck()
            Initialize(directory, dict(policy=policy, discovery=discovery, plan=qualification["plan"], scope=qualification["scope"]),
                       marker=adapter.ALLOWANCE, ledger=adapter.LEDGER, label=label)

    raw = ReadBytes(marker, 32 * 1024 * 1024)
    allowance = json.loads(raw)
    Require(allowance["policy"] == policy and Canonical(ledger) == ledger, f"{label} allowance scope changed")
    discovery = allowance["discovery"]
    snapshot = allowance["scope"]["snapshot"]
    with closing(OpenOwner(ledger)) as db:
        Require(db.execute("SELECT pin FROM allowance").fetchall() == [(sha256(raw).hexdigest(),)],
                f"{label} ledger does not match the fixed allowance")
        for _ in range(len(SLOTS) + 1):
            with ExitStack() as stack:
                recheck = adapter.Watch(stack, learning, run, config, settings)
                summary, qualification = adapter.CheckQualification(learning, run, save, digest_file, discovery)
                Require(qualification.get("plan") == allowance["plan"] and qualification.get("scope") == allowance["scope"],
                        f"{label} did not replay the charged plan")
                requests = adapter.FrozenPlan(qualification, run, config, settings, policy)
                with Transaction(db):
                    attempts, sealed = CheckSlots(db, directory, config, settings, qualification, requests, label=label)
                    recheck()
                    if launch:
                        for slot, pin in enumerate(sealed):
                            if attempts[slot][2] is None:
                                db.execute("UPDATE calls SET report=? WHERE slot=? AND report IS NULL", (pin, slot))
                    progress = dict(attempts=len(attempts), reports=sealed, budget=len(SLOTS))
                    if len(sealed) == len(SLOTS):
                        Require(qualification["status"] == "qualified_typed_switch" and qualification.get("reports") == sealed,
                                f"three {label} seals did not establish the typed qualification")
                        return adapter.Publish(run, save, digest_file, summary, qualification, dict(progress, status="sealed"))
                    if len(attempts) > len(sealed):
                        reason = f"charged {label} slot awaits a sealed report or owner recovery"
                        return adapter.Publish(run, save, digest_file, summary, qualification, dict(progress, status="held", reason=reason))
                    slot = len(attempts)
                    control = qualification["controls"][slot]
                    if not launch or control["status"] != "native_ready":
                        reason = control["reason"] if launch else f"{label} dispatch requires explicit opt-in"
                        return adapter.Publish(run, save, digest_file, summary, qualification, dict(progress, status="held", reason=reason))
                    request, _ = requests[slot]
                    folder = directory / str(slot)
                    adapter.CheckNative(config, policy, settings, snapshot)
                    recheck()
                    Require(ReadBytes(marker, 32 * 1024 * 1024) == raw, f"{label} allowance changed before charge")
                    db.execute("INSERT INTO calls VALUES (?,?,NULL)", (slot, Serialize(request)))
                adapter.CheckNative(config, policy, settings, snapshot)
                recheck()
                Require(ReadBytes(marker, 32 * 1024 * 1024) == raw, f"{label} allowance changed before launch")
                folder.mkdir()
                Canonical(folder)
                adapter.CapturePinned(config, policy["config_sha256"], folder, request)
    raise ValueError(f"{label} reached the fixed allowance without a final comparison")


def Attach(learning, offset_comparison, run, save, digest_file, *, dispatch=False):
    """Advance only the explicit offset validation allowance through ProgressCapture."""
    profile = learning.get("offset_validation_owner")
    active = False
    try:
        Require(type(dispatch) is bool, "invalid offset validation dispatch mode")
        if profile:
            directory = Path(profile["directory"])
            active = Present(directory / ALLOWANCE) or Present(directory / LEDGER)
            directory, config, settings, policy = Policy(learning, profile)
            launch = dispatch and profile.get("automatic") is True
            if active or launch:
                active = True
                discovery = None if Present(directory / ALLOWANCE) else Discovery(run, offset_comparison)
                return Advance(learning, run, save, digest_file, directory, config, settings, policy, discovery, launch)
            reason = "offset validation dispatch requires explicit opt-in"
        else:
            reason = "offset validation awaits a fixed guard owner allowance"
    except ERRORS as error:
        reason = str(error)[:350]
        if active:
            return dict(status="held", reason=reason, capture_authorized=False, registry_admission=False,
                        dispatch=dict(status="held", reason=reason))
    summary = Qualify(learning, offset_comparison, run, save, digest_file)
    return dict(summary, dispatch=dict(status="held", reason=reason)) if summary else None
