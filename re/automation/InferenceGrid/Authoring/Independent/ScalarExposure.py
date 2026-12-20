"""Persist exact research source exclusions separately from capture accounting."""
from contextlib import closing
from hashlib import sha256
import json
import sqlite3
import os
from pathlib import Path
from fnmatch import fnmatchcase


def Ledger(output):
    path = output / "ScalarExposure.sqlite3"
    seal = output / "ScalarExposure.json"
    if path.is_symlink() or seal.is_symlink():
        raise ValueError("redirected scalar exposure ledger")
    if seal.exists() and not path.is_file():
        raise ValueError("missing scalar exposure database")
    db = sqlite3.connect(path, timeout=30)
    try:
        db.execute("create table if not exists sources (digest text primary key, first_seen text not null)")
        if seal.exists():
            expected, _ = Entries(seal)
            if Checkpoint(db, expected["count"]) != expected:
                raise ValueError("scalar exposure history rolled back")
        return db
    except BaseException:
        db.close()
        raise


def Checkpoint(db, limit=-1):
    rows = db.execute("select digest from sources order by rowid limit ?", (limit,)).fetchall()
    return dict(count=len(rows), sha256=sha256("".join(row[0] for row in rows).encode()).hexdigest())


def Seal(output, db):
    path = output / "ScalarExposure.json"
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(Checkpoint(db)), encoding="utf-8")
    os.replace(temporary, path)


def Record(output, pins, origin):
    if not pins:
        return
    with closing(Ledger(output)) as db:
        with db:
            Add(db, pins, origin)
        Seal(output, db)


def Add(db, pins, origin):
    rows = set(pins)
    if not rows:
        return
    if any(not isinstance(pin, str) or len(pin) != 64 or set(pin) - set("0123456789abcdef") for pin in rows):
        raise ValueError("invalid scalar exposure digest")
    db.executemany("insert or ignore into sources values (?,?)", ((pin, origin) for pin in sorted(rows)))


def Entries(path):
    if path.resolve(strict=True) != path.absolute():
        raise ValueError("redirected scalar evidence")
    raw = path.read_bytes()
    return json.loads(raw), sha256(raw).hexdigest()


def Paths(folder, *patterns):
    if folder.is_symlink() or folder.is_junction():
        raise ValueError("redirected scalar evidence")
    try:
        with os.scandir(folder) as listing:
            children = list(listing)
    except FileNotFoundError:
        return
    parts = [pattern.partition("/") for pattern in patterns]
    for entry in children:
        tails = {tail for name, _, tail in parts if fnmatchcase(entry.name.lower(), name.lower())}
        if not tails:
            continue
        if entry.is_symlink() or entry.is_junction():
            raise ValueError("redirected scalar evidence")
        if entry.is_dir() and tails - {""}:
            yield from Paths(Path(entry.path), *(tails - {""}))
        elif "" in tails and entry.is_file():
            yield Path(entry.path)


def Prior(output, db):
    for path in Paths(output / "Scalars", "*/ScalarCatalogue.json"):
        catalogue, origin = Entries(path)
        key = sha256(json.dumps(catalogue, sort_keys=True, allow_nan=False).encode()).hexdigest()
        if path.parent.name != key:
            raise ValueError("changed historical scalar catalogue")
        pins = set(catalogue.get("exposed_sources", ()))
        for rule in catalogue["rules"]:
            pins.update(rule["training_sources"])
            pins.update(rule["validation_sources"])
        Add(db, pins, origin)


def Receipts(output, db):
    captures = output / "Captures"
    for pattern in ("*/*.json", "*/Retired/*/*.json"):
        for path in Paths(captures, pattern):
            if path.name.startswith("result-"):
                continue
            report, origin = Entries(path)
            if not isinstance(report, dict) or ("archives" not in report and "native_rejection" not in report):
                raise ValueError("unknown capture receipt: " + str(path))
            for key in ("archives", "curve_geometry_witnesses"):
                Add(db, (a["sha256"] for a in report.get(key, [])), origin)


def Batches(output, db):
    declared, files = set(), set()
    # First-phase recovery moves the recipe folder. Second-phase recovery moves its children.
    roots = ("*/Native/Case*/*", "*/Native/f-*/*/*", "*/Native/f-*/*")
    patterns = [root + suffix for root in roots for suffix in ("/*", "/curve-witnesses/*.SLDPRT")]
    for path in Paths(output / "Batches", *patterns):
        if path.suffix.lower() == ".sldprt" and not path.name.startswith("~$"):
            files.add(path)
        if path.name.lower() != "receipt.json":
            continue
        report, origin = Entries(path)
        for item in report["native_files"]:
            name = item["file"]
            if path.with_name(name).name != name:
                raise ValueError("unexpected archive filename")
            Add(db, [item["sha256"]], origin)
            declared.add(path.with_name(name))
    for path in files - declared:
        Add(db, [sha256(path.read_bytes()).hexdigest()], str(path.relative_to(output)))


def History(output, current):
    Record(output, current, "learner")
    with closing(Ledger(output)) as db:
        with db:
            Prior(output, db)
            Receipts(output, db)
            Batches(output, db)
        Seal(output, db)
        return [row[0] for row in db.execute("select digest from sources order by digest")]


def RequirePublished(root):
    try:
        (root / "ScalarExposurePending.json").lstat()
    except FileNotFoundError:
        return
    except OSError as exc:
        raise ValueError("scalar capture history unavailable") from exc
    raise ValueError("pending scalar capture history, republish after drain")


def CheckHistory(catalogue_path, catalogue):
    path = Path(catalogue_path).absolute()
    if path.parent.parent.name != "Scalars":
        if catalogue.get("exposure_checkpoint") is not None:
            raise ValueError("scalar catalogue outside its registry")
        return
    root = path.parents[2]
    RequirePublished(root)
    database = root / "ScalarExposure.sqlite3"
    seal = root / "ScalarExposure.json"
    if not database.exists() and not seal.exists() and "exposure_checkpoint" not in catalogue:
        return
    try:
        checkpoint, _ = Entries(seal)
        if checkpoint != catalogue.get("exposure_checkpoint") or database.is_symlink():
            raise ValueError("stale scalar catalogue, republish after drain")
        with closing(sqlite3.connect(database.as_uri() + "?mode=ro", uri=True, timeout=1)) as db:
            if Checkpoint(db) != checkpoint:
                raise ValueError("unpublished scalar source history")
        RequirePublished(root)
        if Entries(seal)[0] != checkpoint:
            raise ValueError("stale scalar catalogue, republish after drain")
    except (OSError, sqlite3.Error) as exc:
        raise ValueError("scalar source history unavailable") from exc
