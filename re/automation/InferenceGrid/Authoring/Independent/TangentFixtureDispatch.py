# SPDX-License-Identifier: MIT
"""One fixed allowance for an owned author and fresh reopen of the tangent fixture."""

from argparse import ArgumentParser
from contextlib import closing
from hashlib import file_digest, sha256
import json
from math import isfinite
from os import fsync, getpid
from pathlib import Path
import sqlite3
import stat
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / "re/automation"))

from ApplicationWorkers.WindowsIdentity import peer_matches, process_start
from CaptureTools.Catalogue.SolidWorks.RunSolidPhase import RunSolidPhase
from InferenceGrid.Authoring.Independent.TangentChainBoundary import ANGLE, Geometry as BoundaryGeometry, SCHEMA as BOUNDARY_SCHEMA
from InferenceGrid.Authoring.ProgressCapture import Guard, Read, Worktree

FEATURE = "family:fillet:constant-radius-fillet"
RECIPE = "fillet-constant"
SCHEMA = "kit-solidworks-tangent-fillet-fixture/1"
PHASES = ("tangent-author", "tangent-reopen")
FILES = ("Seed.SLDPRT", "PropagationOff.SLDPRT", "PropagationOn.SLDPRT")
REQUEST = "FixtureRequest.json"
ADMISSION = "TangentFixtureAdmission.json"
REPORT = "TangentFixtureReport.json"
AUTHOR = "TangentFilletAuthor.json"
REOPEN = "TangentFilletReopen.json"
DIMENSIONS = ("width_mm", "height_mm", "depth_mm", "corner_radius_mm", "fillet_radius_mm")
ERRORS = (KeyError, TypeError, ValueError, OSError, RuntimeError, sqlite3.Error, subprocess.SubprocessError)


def Require(condition, reason):
    if not condition:
        raise ValueError(reason)


def Pin(path):
    with path.open("rb") as file:
        return file_digest(file, "sha256").hexdigest()


def Record(value):
    return (json.dumps(value, sort_keys=True, allow_nan=False) + "\n").encode()


def WriteNew(path, raw):
    with path.open("xb") as file:
        file.write(raw)
        file.flush()
        fsync(file.fileno())


def Canonical(path):
    path = Path(path)
    Require(path.is_absolute() and path.resolve(strict=True) == path, f"redirected tangent fixture path: {path.name}")
    return path


def CheckFile(path, *, missing=False):
    try:
        attrs = path.lstat()
    except FileNotFoundError:
        if missing:
            return
        raise ValueError(f"missing tangent fixture owner input: {path.name}") from None
    Require(stat.S_ISREG(attrs.st_mode) and attrs.st_nlink == 1
            and not (getattr(attrs, "st_file_attributes", 0) & 0x400),
            f"redirected tangent fixture file: {path.name}")


def OwnerDb(path, *, create=False, read_only=False):
    CheckFile(path, missing=create)
    for suffix in ("-journal", "-shm", "-wal"):
        CheckFile(path.with_name(path.name + suffix), missing=True)
    mode = "ro" if read_only else "rwc" if create else "rw"
    return sqlite3.connect(path.as_uri() + f"?mode={mode}", uri=True, isolation_level=None, timeout=0)


def ValidateRequest(raw):
    request = json.loads(raw)
    Require(isinstance(request, dict), "unexpected tangent fixture request")
    boundary = request.get("schema") == BOUNDARY_SCHEMA
    fields = {"schema", "role", *DIMENSIONS}
    if boundary:
        fields.add(ANGLE)
    Require(request.keys() == fields and request["schema"] in (SCHEMA, BOUNDARY_SCHEMA)
            and request["role"] == "native-switch-challenge", "unexpected tangent fixture request")
    values = [request[field] for field in DIMENSIONS]
    Require(all(type(value) in (float, int) and 0 < value <= 100 and isfinite(value) for value in values),
            "invalid tangent fixture dimensions")
    width, height, depth, corner, radius = (value / 1000 for value in values)
    Require(.025 <= width <= .100 and .020 <= height <= .100 and .008 <= depth <= .050
            and .004 <= corner <= min(width, height) / 3 and .0005 <= radius <= min(corner / 3, depth / 4),
            "tangent fixture dimensions are outside the bounded domain")
    if boundary:
        BoundaryGeometry(request)


def Scope(profile, snapshot):
    Require(type(profile["capture_budget"]) is int and profile["capture_budget"] == 1,
            "tangent fixture owner has no fixed capture allowance")
    config = Canonical(profile["config"])
    config_pin = profile["sha256"]
    settings = Read(config, config_pin)
    Require(type(settings.get("tangent_fixture_capture_budget")) is int
            and settings["tangent_fixture_capture_budget"] == 1,
            "native guard has no fixed tangent fixture capture allowance")
    Guard(config, snapshot, FEATURE, RECIPE)
    host = Canonical(settings["host"])
    host_pin = settings["host_sha256"]
    native = Read(host, host_pin)
    Require(native["verification_mode"] == "fresh_process" and not native.get("routine_queue")
            and type(native.get("desktop_workers")) is int and native["desktop_workers"] > 0,
            "tangent fixture requires an independent desktop oracle")
    for key in ("executable", "interop_assembly"):
        Require(Path(native[key]).is_absolute() and Path(native[key]).resolve(strict=True).is_file(),
                "tangent fixture host path is invalid")
    root = Canonical(settings["capture_root"])
    revision = settings["capture_revision"]
    Require(root == ROOT, "tangent fixture dispatcher is outside the pinned capture worktree")
    Worktree(root, revision)
    output = Canonical(profile["directory"])
    claims = Canonical(config.parent / "ProgressCapture")
    Require(output.is_dir() and not output.is_relative_to(ROOT) and not output.is_relative_to(claims),
            "tangent fixture owner directory is outside its permitted scope")
    CheckFile(claims / "Owner.sqlite3")
    return config, host, native, output, claims, revision


def Check(profile, snapshot, scope):
    config, host, native, _, _, revision = scope
    settings = Read(config, profile["sha256"])
    Require(settings["capture_revision"] == revision and Read(host, settings["host_sha256"]) == native,
            "tangent fixture capture inputs changed")
    Guard(config, snapshot, FEATURE, RECIPE)


def Ledger(claims):
    return claims / "TangentFixture.sqlite3"


def Charge(profile, snapshot, request_sha256, raw, scope):
    _, _, _, output, claims, revision = scope
    Require(not Ledger(claims).exists() and not any(output.iterdir()),
            "tangent fixture allowance was already charged or the owner directory is occupied")
    pid = getpid()
    started = process_start(pid)
    Require(started is not None, "could not identify the tangent fixture owner")
    admission = dict(schema=SCHEMA, profile=profile, snapshot=snapshot, revision=revision,
                     request_sha256=request_sha256, pid=pid, started=started, budget=1)
    frozen = Record(admission)
    with closing(OwnerDb(Ledger(claims), create=True)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE fixture (id INTEGER PRIMARY KEY CHECK(id=1), admission TEXT NOT NULL, report TEXT)")
        db.execute("CREATE TABLE phases (phase TEXT PRIMARY KEY, status TEXT NOT NULL, receipt TEXT)")
        db.execute("INSERT INTO fixture VALUES (1, ?, NULL)", (sha256(frozen).hexdigest(),))
        db.execute("INSERT INTO phases VALUES (?, 'charged', NULL)", (PHASES[0],))
    WriteNew(output / REQUEST, raw)
    WriteNew(output / ADMISSION, frozen)
    return admission


def ReopenOwnerLock(path):
    with closing(OwnerDb(path, read_only=True)) as db:
        try:
            db.execute("SELECT 1 FROM sqlite_master LIMIT 1").fetchone()
        except sqlite3.OperationalError as error:
            if error.sqlite_errorcode in (sqlite3.SQLITE_BUSY, sqlite3.SQLITE_LOCKED):
                return
            raise
    raise ValueError("tangent fixture owner does not hold the shared capture lock")


def NativePhase(output, phase, pid):
    owner_path = output / f"{phase}-owner.json"
    native_path = output / f"{phase}-native.json"
    owner = Read(owner_path)
    native = Read(native_path)
    Require(owner["phase"] == native["phase"] == phase and owner["pid"] == native["pid"] == pid
            and type(pid) is int and pid > 0 and type(owner["created"]) is int and owner["created"] > 0
            and owner["owned_process_exit_observed"] is True and owner["forced_owned_cleanup"] is False
            and owner["unrelated_processes_preserved"] is True and owner["native_exit_code"] == 0
            and owner["existing_processes_before"] == owner["existing_processes_after"] == []
            and native["initial_documents"] == 0 and native["background_control"] is True
            and native["normal_exit_requested"] is True and native["cleanup_errors"] == []
            and "failure" not in native, "tangent fixture phase lacks a clean owned process exit")
    return dict(pid=pid, created=owner["created"], owner_sha256=Pin(owner_path), native_sha256=Pin(native_path))


def AuthorSeal(output, request_sha256):
    author_path = output / AUTHOR
    author_pin = Pin(author_path)
    author = Read(author_path, author_pin)
    Require(author["schema"] == SCHEMA and author["request_sha256"] == request_sha256
            and isinstance(author["build"], str) and author["build"], "tangent fixture author scope changed")
    owner = NativePhase(output, PHASES[0], author["authoring_pid"])
    for name, saved in zip(FILES, author["saves"], strict=True):
        path = Canonical(output / name)
        Require(saved["file"] == name and 0 < saved["size_bytes"] == path.stat().st_size
                and saved["sha256"] == Pin(path) and saved["save_errors"] == saved["save_warnings"] == 0,
                "tangent fixture archive changed after authoring")
    return dict(receipt_sha256=author_pin, owner=owner, build=author["build"], saves=author["saves"])


def ReopenSeal(output, request_sha256, author):
    path = output / REOPEN
    pin = Pin(path)
    reopen = Read(path, pin)
    owner = NativePhase(output, PHASES[1], reopen["reopen_pid"])
    Require(reopen["schema"] == SCHEMA and reopen["request_sha256"] == request_sha256
            and reopen["author_sha256"] == author["receipt_sha256"] and reopen["build"] == author["build"]
            and reopen["authoring_pid"] == author["owner"]["pid"] != owner["pid"]
            and author["owner"]["created"] < owner["created"]
            and reopen["status"] in ("measured_discriminator", "held")
            and reopen["native_acceptance"] == "not_established",
            "tangent fixture reopen differs from the clean fresh-process author scope")
    for saved, observed, expected in zip(author["saves"], reopen["observations"], (None, False, True), strict=True):
        Require(observed["file"] == saved["file"] and observed["source_sha256"] == saved["sha256"]
                and observed.get("tangent_propagation") is expected, "tangent fixture reopen archive or switch changed")
    return dict(receipt_sha256=pin, owner=owner, status=reopen["status"], reason=reopen["reason"])


def PhaseGate(phase, output, request, executable_path, interop_path):
    output = Canonical(output)
    Require(Canonical(request) == output / REQUEST, "tangent fixture owner request path changed")
    admission_path = output / ADMISSION
    CheckFile(admission_path)
    admission_pin = Pin(admission_path)
    admission = Read(admission_path, admission_pin)
    profile, snapshot = admission["profile"], admission["snapshot"]
    Require(admission["schema"] == SCHEMA and admission["budget"] == 1
            and peer_matches(admission["pid"], admission["started"]), "tangent fixture owner is not live")
    scope = Scope(profile, snapshot)
    _, _, host, owned_output, claims, revision = scope
    Require(output == owned_output and admission["revision"] == revision
            and Pin(request) == admission["request_sha256"]
            and Path(executable_path).resolve(strict=True) == Path(host["executable"]).resolve(strict=True)
            and Path(interop_path).resolve(strict=True) == Path(host["interop_assembly"]).resolve(strict=True),
            "tangent fixture request, revision or native host changed")
    ReopenOwnerLock(claims / "Owner.sqlite3")
    with closing(OwnerDb(Ledger(claims))) as db, db:
        db.execute("BEGIN IMMEDIATE")
        Require(db.execute("SELECT admission,report FROM fixture WHERE id=1").fetchone() == (admission_pin, None),
                "tangent fixture phase lacks its durable owner charge")
        author_pin = None
        if phase == PHASES[1]:
            author = AuthorSeal(output, admission["request_sha256"])
            receipt = sha256(Record(author)).hexdigest()
            Require(db.execute("SELECT status,receipt FROM phases WHERE phase=?", (PHASES[0],)).fetchone()
                    == ("complete", receipt), "tangent fixture reopen requires a sealed owned author phase")
            author_pin = author["receipt_sha256"]
        Check(profile, snapshot, scope)
        Require(db.execute("UPDATE phases SET status='running' WHERE phase=? AND status='charged'", (phase,)).rowcount == 1,
                "tangent fixture phase is uncharged or already consumed")
    return dict(status="charged_owner", phase=phase, request_sha256=admission["request_sha256"], author_sha256=author_pin)


def Existing(claims, output, profile, snapshot, request_sha256):
    with closing(OwnerDb(Ledger(claims), read_only=True)) as db:
        row = db.execute("SELECT admission,report FROM fixture WHERE id=1").fetchone()
        Require(row is not None, "tangent fixture allowance was interrupted")
        admission_pin, report_pin = row
        Require((output / ADMISSION).is_file(), "tangent fixture allowance was already charged to another owner")
        admission = Read(output / ADMISSION, admission_pin)
        Require(admission["profile"] == profile and admission["snapshot"] == snapshot
                and admission["request_sha256"] == request_sha256 and Pin(output / REQUEST) == request_sha256,
                "tangent fixture allowance was already charged to another request")
        Require(report_pin is not None, "tangent fixture allowance already charged without sealed completion")
        result = Read(output / REPORT, report_pin)
        author = AuthorSeal(output, request_sha256)
        reopen = ReopenSeal(output, request_sha256, author)
        expected = {(phase, "complete", sha256(Record(receipt)).hexdigest())
                    for phase, receipt in zip(PHASES, (author, reopen), strict=True)}
        Require(result["author"] == author and result["reopen"] == reopen
                and result["status"] == reopen["status"] and result["reason"] == reopen["reason"]
                and set(db.execute("SELECT phase,status,receipt FROM phases")) == expected,
                "sealed tangent fixture completion changed")
    return dict(result, report_sha256=report_pin, replayed=True)


def Dispatch(profile, request_path, request_sha256, snapshot, *, live=False):
    """Inspect eligibility by default. A live call can spend only the frozen allowance."""
    result = dict(status="held", capture_authorized=False, native_acceptance="not_established")
    try:
        Require(type(live) is bool, "invalid tangent fixture dispatch mode")
        raw = Canonical(request_path).read_bytes()
        Require(sha256(raw).hexdigest() == request_sha256, "tangent fixture request pin changed")
        ValidateRequest(raw)
        scope = Scope(profile, snapshot)
        _, _, native, output, claims, revision = scope
        if Ledger(claims).exists():
            return Existing(claims, output, profile, snapshot, request_sha256)
        Require(not any(output.iterdir()), "tangent fixture owner directory is occupied")
        if not live:
            return dict(result, status="eligible", budget=1, phases=PHASES, request_sha256=request_sha256)

        def CheckInputs():
            Check(profile, snapshot, scope)
            Require(Pin(output / REQUEST) == request_sha256, "tangent fixture owner request changed")

        with closing(OwnerDb(claims / "Owner.sqlite3")) as owner:
            owner.execute("BEGIN EXCLUSIVE")
            Check(profile, snapshot, scope)
            Charge(profile, snapshot, request_sha256, raw, scope)
            result["allowance_charged"] = 1
            with closing(OwnerDb(Ledger(claims))) as db:
                for phase in PHASES:
                    CheckInputs()
                    Require(db.execute("SELECT status FROM phases WHERE phase=?", (phase,)).fetchone() == ("charged",),
                            "tangent fixture phase does not have a durable charge")
                    RunSolidPhase(output / REQUEST, output, native, phase, WaitCheck=CheckInputs)
                    CheckInputs()
                    Worktree(ROOT, revision)
                    author = AuthorSeal(output, request_sha256)
                    if phase == PHASES[1]:
                        Require(db.execute("SELECT receipt FROM phases WHERE phase=?", (PHASES[0],)).fetchone()
                                == (sha256(Record(author)).hexdigest(),), "tangent fixture author seal changed during reopen")
                    receipt = author if phase == PHASES[0] else ReopenSeal(output, request_sha256, author)
                    with db:
                        db.execute("BEGIN IMMEDIATE")
                        Require(db.execute("UPDATE phases SET status='complete',receipt=? WHERE phase=? AND status='running'",
                                           (sha256(Record(receipt)).hexdigest(), phase)).rowcount == 1,
                                "tangent fixture phase ran without its charged owner gate")
                        if phase == PHASES[0]:
                            db.execute("INSERT INTO phases VALUES (?, 'charged', NULL)", (PHASES[1],))
                result.update(status=receipt["status"], reason=receipt["reason"], author=author, reopen=receipt)
                final = Record(result)
                WriteNew(output / REPORT, final)
                report_pin = sha256(final).hexdigest()
                Require(db.execute("UPDATE fixture SET report=? WHERE id=1 AND report IS NULL", (report_pin,)).rowcount == 1,
                        "tangent fixture completion conflicted")
        return dict(result, report_sha256=report_pin, replayed=False)
    except ERRORS as error:
        return dict(result, status="held", reason=str(error)[:300])


def Main():
    parser = ArgumentParser(allow_abbrev=False)
    parser.add_argument("--phase", choices=PHASES)
    parser.add_argument("--request", required=True, type=Path)
    parser.add_argument("--output", type=Path)
    parser.add_argument("--executable", type=Path)
    parser.add_argument("--interop", type=Path)
    parser.add_argument("--profile", type=Path)
    parser.add_argument("--request-sha256")
    parser.add_argument("--snapshot")
    options = parser.parse_args()
    if options.phase:
        try:
            value = PhaseGate(options.phase, options.output, options.request, options.executable, options.interop)
        except ERRORS as error:
            parser.exit(2, f"tangent fixture phase refused: {error}\n")
    else:
        if not (options.profile and options.request_sha256 and options.snapshot):
            parser.error("inspection requires --profile, --request-sha256 and --snapshot")
        value = Dispatch(Read(options.profile), options.request, options.request_sha256, options.snapshot)
    print(Record(value).decode(), end="")


if __name__ == "__main__":
    Main()
