# SPDX-License-Identifier: MIT
"""Spend one fixed allowance on the three ordinary tangent switch controls."""

from contextlib import ExitStack, closing
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent), str(HERE.parents[2])]

from ConditionalCutCycle import ClaimName, OpenOwner, Serialize, Transaction
from ExperimentPlan import Normalize
from NativeAcceptance.Records import ReadBytes
from OperationFields import Require
from ProgressCapture import Admit, Guard, Read, Worktree
from Records import digest
from TangentFixtureDispatch import Canonical, WriteNew
from WorkingOffsetChallenge import Database, ERRORS
from WorkingOffsetComparison import LoadReport
from WorkingTangentComparison import ARTIFACT, Attach as Compare
from WorkingTangentFixture import CHALLENGE, FEATURE, RECIPE


MARKER = "TangentSwitchScope.json"
LEDGER = "TangentSwitch.sqlite3"
SLOTS = range(3)


def Present(path):
    return path.exists() or path.is_symlink()


def Policy(learning, profile):
    guard = learning["radius_owner"]
    config = Canonical(profile["config"])
    Require(config == Canonical(guard["config"]) and profile["sha256"] == guard["sha256"],
            "tangent comparison owner does not share the working guard")
    settings = Read(config, profile["sha256"])
    Require(type(profile["capture_budget"]) is int and profile["capture_budget"] == len(SLOTS)
            and type(settings.get("tangent_switch_capture_budget")) is int
            and settings["tangent_switch_capture_budget"] == len(SLOTS),
            "ordinary tangent controls require one fixed three-case guard allowance")
    directory = Canonical(profile["directory"])
    Require(directory == Canonical(settings["tangent_switch_owner_directory"])
            and directory.is_dir() and directory != Path(guard["directory"]).absolute(),
            "ordinary tangent allowance directory differs from the guard owner")
    if learning.get("tangent_owner"):
        Require(directory != Path(learning["tangent_owner"]["directory"]).absolute(),
                "ordinary tangent controls require their own allowance directory")
    policy = dict(version=1, config=str(config), config_sha256=profile["sha256"], directory=str(directory),
                  budget=len(SLOTS), baseline=learning["baseline"], build=learning["build"])
    return directory, config, settings, policy


def CheckedComparison(learning, challenge, run, save, digest_file):
    summary = Compare(learning, challenge, run, save, digest_file)
    Require(summary is not None, "no tangent comparison")
    if "sha256" not in summary:
        return summary, None
    raw = ReadBytes(run / ARTIFACT, 16 * 1024 * 1024)
    Require(sha256(raw).hexdigest() == summary["sha256"], "tangent comparison receipt changed")
    return summary, json.loads(raw)


def PublishComparison(run, save, digest_file, summary, comparison):
    path = run / ARTIFACT
    prior = json.loads(ReadBytes(path)) if Present(path) else None
    if prior and prior.get("reports"):
        Require(prior == comparison, "existing tangent comparison is sealed to other evidence")
    elif prior != comparison:
        save(path, comparison)
    return dict(summary, sha256=digest_file(path))


def InitialScope(learning, challenge, run, comparison, settings, policy):
    rows = comparison["controls"]
    Require([row["slot"] for row in rows] == list(SLOTS) and all(row["status"] == "native_ready" for row in rows),
            "fresh three-case tangent allowance requires three unattempted admitted controls")
    requests = [row["frozen_request"] for row in rows]
    proposal = learning["tangent_candidates"].get("proposal") or dict(path=str(run / CHALLENGE), sha256=challenge["sha256"])
    raw = ReadBytes(Canonical(proposal["path"]), 1024 * 1024)
    seal = comparison["freeze"]
    Require(sha256(raw).hexdigest() == proposal["sha256"] == seal["proposal"]
            and all(request["switch_freeze"] == dict(seal, slot=slot) for slot, request in enumerate(requests)),
            "tangent requests are not pinned to the same admitted proposal")
    ctx = SimpleNamespace(config=settings)
    normalized = [Normalize(ctx, request["case"]) for request in requests]
    keys = [ClaimName(case) for case in normalized]
    normalized_pins = [digest(case) for case in normalized]
    Require(len(set(keys)) == len(SLOTS) and normalized_pins == [row["normalized_sha256"] for row in json.loads(raw)["controls"]],
            "tangent controls share a claim or changed pinned normalization")
    return dict(policy=policy, freeze=seal, snapshot=comparison["snapshot"], requests=requests,
                claims=keys, normalized=normalized_pins), raw


def Initialize(directory, scope, proposal):
    Require(not any(directory.iterdir()), "tangent switch allowance requires an empty owner directory")
    WriteNew(directory / MARKER, Serialize(scope))
    WriteNew(directory / CHALLENGE, proposal)
    with closing(OpenOwner(directory / LEDGER)) as db, Transaction(db):
        db.execute("CREATE TABLE allowance (pin TEXT NOT NULL)")
        db.execute("INSERT INTO allowance VALUES (?)", (sha256(Serialize(scope)).hexdigest(),))
        db.execute("CREATE TABLE calls (slot INTEGER PRIMARY KEY CHECK (slot BETWEEN 0 AND 2), "
                   "request TEXT NOT NULL, report TEXT)")


def NativeCheck(directory, config, settings, scope, *, initialized=True):
    Read(config, scope["policy"]["config_sha256"])
    host = Read(Canonical(settings["host"]), settings["host_sha256"])
    Require(host["verification_mode"] == "fresh_process" and host.get("desktop_workers"),
            "ordinary tangent controls require a desktop oracle and independent reopen")
    Worktree(Canonical(settings["capture_root"]), settings["capture_revision"])
    Guard(config, scope["snapshot"], FEATURE, RECIPE)
    if initialized:
        Require(ReadBytes(directory / MARKER, 1024 * 1024) == Serialize(scope), "tangent allowance changed")


def CapturePinned(config, config_pin, folder, request):
    WriteNew(folder / "ProgressCaptureRequest.json", Serialize(request))
    child = subprocess.run([sys.executable, "-I", "-B", str(HERE.parent / "ProgressCapture.py"),
                            str(config), str(folder), config_pin], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if child.returncode:
        reason = child.stderr.strip().splitlines()
        raise ValueError(reason[-1] if reason else "native tangent capture subprocess refused the case")


def Slots(db, directory, config, settings, scope, comparison):
    requests = scope["requests"]
    Require(len(requests) == len(scope["claims"]) == len(scope["normalized"]) == len(SLOTS)
            and comparison["freeze"] == scope["freeze"]
            and comparison["snapshot"] == scope["snapshot"]
            and comparison["capture_revision"] == settings["capture_revision"], "tangent comparison pins changed")
    attempts = db.execute("SELECT slot, request, report FROM calls ORDER BY slot").fetchall()
    Require([row[0] for row in attempts] == list(SLOTS)[:len(attempts)], "invalid tangent allowance roster")
    reports = comparison.get("reports")
    controls = comparison.get("controls")
    Require((reports is not None and len(reports) == len(SLOTS)) or
            (controls is not None and [c["slot"] for c in controls] == list(SLOTS)),
            "comparison did not check all tangent controls")
    sealed = []
    for slot, request in enumerate(requests):
        claim = config.parent / "ProgressCapture" / scope["claims"][slot]
        folder = directory / str(slot)
        ready = controls[slot]["status"] if controls is not None else "sealed"
        if slot >= len(attempts):
            Require(not Present(folder) and not Present(claim) and ready not in ("sealed", "awaiting_report"),
                    "tangent control has no matching allowance charge")
            if ready == "native_ready":
                Require(controls[slot]["frozen_request"] == request, "tangent request changed before dispatch")
            continue
        _, request_body, prior = attempts[slot]
        Require(request_body == Serialize(request), "tangent allowance charge belongs to another request")
        if Present(claim):
            owned = Read(claim)
            expected = Admit(request["case"], request, owned["normalized"], settings["capture_revision"], settings["host_sha256"])
            Require(Canonical(folder) == folder and owned == dict(expected, folder=str(folder))
                    and ClaimName(owned["normalized"]) == claim.name
                    and digest(owned["normalized"]) == scope["normalized"][slot]
                    and Read(folder / "ProgressCaptureRequest.json") == request and Read(folder / "Admission.json") == expected,
                    "tangent native claim is outside its charged slot")
        if ready != "sealed":
            Require(prior is None and (not Present(folder / "Report.json") or Present(claim)),
                    "previously sealed tangent report is missing")
            Require(slot + 1 == len(attempts), "tangent allowance advanced past an unsealed control")
            continue
        Require(Present(claim), "tangent report lacks its charged native claim")
        pin = sha256(ReadBytes(folder / "Report.json", 16 * 1024 * 1024)).hexdigest()
        Require((prior is None or prior == pin) and (reports is None or reports[slot] == pin),
                "sealed tangent comparison report changed")
        if prior is None and reports is None:
            tracked = {}
            ctx = SimpleNamespace(guard=config.parent, config=settings)
            path, report, _ = LoadReport(ctx, request, owned["normalized"], tracked, label="tangent")
            Require(path == claim and report == folder / "Report.json" and tracked[report] == pin,
                    "partial tangent seal changed after comparison")
        sealed.append(pin)
    return attempts, sealed


def Advance(learning, challenge, run, profile, dispatch, comparison_context, publish):
    directory, config, settings, policy = Policy(learning, profile)
    launch = dispatch and profile.get("automatic") is True
    marker = directory / MARKER
    ledger = directory / LEDGER
    if not Present(marker) and not Present(ledger) and not launch:
        return dict(status="held", reason="ordinary tangent dispatch requires explicit opt-in")

    with ExitStack() as stack:
        evidence = []
        Database(stack, Path(learning["store"]).absolute() / "Exposure.sqlite3", evidence)

        def RecheckExposure():
            Require(all(db.execute("PRAGMA data_version").fetchone() == version for db, version in evidence),
                    "tangent exposure changed during dispatch")

        if not Present(marker) and not Present(ledger):
            summary, comparison = comparison_context()
            Require(comparison is not None and "controls" in comparison, summary["reason"])
            scope, original = InitialScope(learning, challenge, run, comparison, settings, policy)
            NativeCheck(directory, config, settings, scope, initialized=False)
            RecheckExposure()
            Initialize(directory, scope, original)

        raw = ReadBytes(marker, 1024 * 1024)
        scope = json.loads(raw)
        Require(scope["policy"] == policy and Canonical(ledger) == ledger, "ordinary tangent allowance scope changed")
        pinned = dict(path=str(directory / CHALLENGE), sha256=scope["freeze"]["proposal"])
        Require(sha256(ReadBytes(Path(pinned["path"]), 1024 * 1024)).hexdigest() == pinned["sha256"],
                "frozen tangent proposal changed")
        db = stack.enter_context(closing(OpenOwner(ledger)))
        Require(db.execute("SELECT pin FROM allowance").fetchall() == [(sha256(raw).hexdigest(),)],
                "tangent allowance ledger does not match the freeze")
        for _ in range(len(SLOTS) + 1):
            summary, comparison = comparison_context(pinned)
            Require(comparison is not None, summary["reason"])
            with Transaction(db):
                attempts, sealed = Slots(db, directory, config, settings, scope, comparison)
                RecheckExposure()
                publish(summary, comparison)
                if launch:
                    for slot, pin in enumerate(sealed):
                        if attempts[slot][2] is None:
                            db.execute("UPDATE calls SET report=? WHERE slot=? AND report IS NULL", (pin, slot))
                progress = dict(attempts=len(attempts), reports=sealed, budget=len(SLOTS))
                if len(sealed) == len(SLOTS):
                    return dict(progress, status="sealed")
                if len(attempts) > len(sealed):
                    return dict(progress, status="held", reason="charged tangent slot awaits a sealed report or owner recovery")
                slot = len(attempts)
                control = comparison["controls"][slot]
                if not launch or control["status"] != "native_ready":
                    reason = control["reason"] if launch else "ordinary tangent dispatch requires explicit opt-in"
                    return dict(progress, status="held", reason=reason)
                request = scope["requests"][slot]
                folder = directory / str(slot)
                NativeCheck(directory, config, settings, scope)
                RecheckExposure()
                db.execute("INSERT INTO calls VALUES (?,?,NULL)", (slot, Serialize(request)))
            NativeCheck(directory, config, settings, scope)
            RecheckExposure()
            folder.mkdir()
            CapturePinned(config, policy["config_sha256"], folder, request)
        raise ValueError("tangent dispatch reached the fixed allowance without a final comparison")


def Attach(learning, tangent_challenge, run, save, digest_file, *, dispatch=False):
    """Consume seals automatically and launch only through the explicitly enabled guard owner."""
    if not learning.get("tangent_candidates") or not tangent_challenge:
        return None
    profile = learning.get("tangent_switch_owner")
    summary = None
    frozen_scope = False

    def CompareCurrent(proposal=None):
        nonlocal summary, frozen_scope
        if proposal is None:
            summary, full = CheckedComparison(learning, tangent_challenge, run, save, digest_file)
            return summary, full
        frozen_scope = True
        pinned = dict(learning, tangent_candidates=dict(learning["tangent_candidates"], proposal=proposal))
        with TemporaryDirectory(prefix="TangentComparison-", dir=run) as staging:
            return CheckedComparison(pinned, tangent_challenge, Path(staging), save, digest_file)

    def Publish(checked, full):
        nonlocal summary
        summary = PublishComparison(run, save, digest_file, checked, full)

    try:
        Require(type(dispatch) is bool, "invalid ordinary tangent dispatch mode")
        if profile:
            directory = Path(profile["directory"])
            frozen_scope = Present(directory / MARKER) or Present(directory / LEDGER)
            receipt = Advance(learning, tangent_challenge, run, profile, dispatch, CompareCurrent, Publish)
        else:
            receipt = dict(status="held", reason="ordinary tangent controls await a fixed guard owner allowance")
    except ERRORS as error:
        receipt = dict(status="held", reason=str(error)[:350])
        if frozen_scope:
            return dict(status="held", reason=receipt["reason"], capture_authorized=False,
                        registry_admission=False, dispatch=receipt)
    summary = summary or Compare(learning, tangent_challenge, run, save, digest_file)
    return dict(summary, dispatch=receipt)
