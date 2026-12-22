# SPDX-License-Identifier: MIT
"""Fail-closed, read-only case exposure inventory for gap selection."""
from contextlib import closing
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import sqlite3
import sys

from CaseEvidence import CaseToken, ControlTokens
from Records import digest


HASH = re.compile(r"[0-9a-f]{64}\Z")
CASE_TOKEN = re.compile(r"case:[0-9a-f]{64}\Z")
TABLES = {
    "exposure": [("worker", "TEXT", 0, 1), ("token", "TEXT", 0, 2), ("owner", "TEXT", 0, 0)],
    "frozen": [("identity", "TEXT", 0, 1), ("payload", "TEXT", 1, 0)],
    "refused": [("baseline", "TEXT", 0, 1), ("slot", "TEXT", 0, 2), ("reason", "TEXT", 0, 0)],
}
CASE_FILES = {"admission.json", "report.json", "configuredcase.json", "inputcase.json",
              "progresscapturerequest.json"}
NATIVE_EXTENSIONS = {".sldprt", ".sldasm", ".slddrw"}


def _path(path):
    path = Path(path).absolute()
    if path.resolve(strict=True) != path:
        raise ValueError("redirected history path: " + str(path))
    return path


def _read(path):
    path = _path(path)
    if not path.is_file():
        raise ValueError("history is not a file: " + str(path))
    return path.read_bytes()


def _exists(path):
    try:
        path.lstat()
        return True
    except FileNotFoundError:
        return False


def _lock_check(path):
    # SQLite's reader locks alone do not exclude RESERVED or WAL writers.
    for file_path, offset in ((path, 0x40000001), (Path(str(path) + "-shm"), 120)):
        if file_path.is_symlink() or (hasattr(file_path, "is_junction") and file_path.is_junction()):
            raise ValueError("redirected SQLite lock file")
        if not _exists(file_path):
            continue
        _path(file_path)
        with file_path.open("rb") as file:
            if os.name == "nt":
                import msvcrt
                file.seek(offset)
                try:
                    msvcrt.locking(file.fileno(), msvcrt.LK_NBLCK, 1)
                except OSError as error:
                    raise ValueError("exposure store has an active writer or inaccessible lock") from error
                try:
                    pass
                finally:
                    file.seek(offset)
                    msvcrt.locking(file.fileno(), msvcrt.LK_UNLCK, 1)
            elif sys.platform.startswith("linux"):
                import fcntl
                import struct
                if struct.calcsize("P") != 8:
                    raise ValueError("unsupported Linux SQLite lock ABI")
                request = struct.pack("hhqqi4x", fcntl.F_RDLCK, os.SEEK_SET, offset, 1, 0)
                result = fcntl.fcntl(file.fileno(), fcntl.F_GETLK, request)
                if struct.unpack("hhqqi4x", result)[0] != fcntl.F_UNLCK:
                    raise ValueError("exposure store has an active writer")
            else:
                raise ValueError("cannot check SQLite writer locks on this platform")


def _db_files(path):
    paths = (path, Path(str(path) + "-wal"), Path(str(path) + "-journal"))
    if any(p.is_symlink() for p in paths):
        raise ValueError("redirected exposure database or sidecar")
    return tuple((str(p), sha256(_read(p)).hexdigest()) for p in paths if _exists(p))


def _schema(db):
    tables = {row[0] for row in db.execute("select name from sqlite_master where type='table' and name not like 'sqlite_%'")}
    if tables != set(TABLES) or db.execute("select 1 from sqlite_master where type in ('trigger','view') limit 1").fetchone():
        raise ValueError("exposure store schema mismatch")
    for table, expected in TABLES.items():
        actual = [(r[1], r[2].upper(), r[3], r[5]) for r in db.execute("pragma table_info(" + table + ")")]
        if actual != expected:
            raise ValueError("exposure store schema mismatch: " + table)
    if db.execute("pragma integrity_check").fetchall() != [("ok",)]:
        raise ValueError("exposure store integrity check failed")


def _store(db, baseline, snapshot):
    _schema(db)
    row = db.execute("select payload from frozen where identity=?", (baseline,)).fetchone()
    if row is None:
        raise ValueError("missing frozen exposure baseline")
    record = json.loads(row[0])
    if digest(record) != baseline or record.get("control_exposure_version") != 2:
        raise ValueError("changed or unsupported frozen exposure baseline")
    if not isinstance(record.get("held"), dict) or not isinstance(record.get("registry"), dict):
        raise ValueError("unsupported frozen exposure schema")
    if record["registry"]["snapshot"] != snapshot or record["held"]:
        raise ValueError("frozen exposure is stale or incomplete")
    rows = db.execute("select worker, token, owner from exposure").fetchall()
    if any(not all(isinstance(v, str) and v for v in row) or
           (row[1].startswith("case:") and not CASE_TOKEN.fullmatch(row[1])) for row in rows):
        raise ValueError("invalid exposure row")
    workers = record["exposures"]
    if not isinstance(workers, dict) or not workers:
        raise ValueError("missing frozen worker exposure roster")
    if any(owner == "training" and worker not in workers for worker, _, owner in rows):
        raise ValueError("new training worker is absent from the frozen snapshot")
    for worker, pin in workers.items():
        tokens = sorted(token for row_worker, token, owner in rows if row_worker == worker and owner == "training")
        actual = sha256(json.dumps(tokens, separators=(",", ":")).encode("utf-8")).hexdigest()
        if pin != {"count": len(tokens), "sha256": actual}:
            raise ValueError("worker exposure differs from frozen snapshot")
    return {token for _, token, _ in rows}, record


def _frozen_inputs(record, snapshot_path, snapshot_sha256, roots):
    pins = record["pins"]
    manifests = record["manifests"]
    gate = record["gate"]
    if not isinstance(gate, dict) or not gate:
        raise ValueError("missing frozen gate inventory")
    if not isinstance(pins, dict) or not any(Path(name) == snapshot_path and value == snapshot_sha256 for name, value in pins.items()) or not isinstance(manifests, dict) or not manifests:
        raise ValueError("missing frozen input inventory")
    covered = [_path(root) for root in roots]
    for name, expected in (*pins.items(), *gate.items()):
        if not isinstance(expected, str) or not HASH.fullmatch(expected) or sha256(_read(name)).hexdigest() != expected:
            raise ValueError("frozen input changed: " + name)
    for name, reports in manifests.items():
        root = _path(name)
        if not any(root == parent or root.is_relative_to(parent) for parent in covered):
            raise ValueError("frozen exposure root is not inventoried: " + name)
        current = sorted(entry[0] for entry in _walk(root) if entry[1] == "file" and Path(entry[0]).name.lower() == "report.json")
        if not isinstance(reports, list) or not {Path(path) for path in reports}.issubset({Path(path) for path in current}) or any(Path(path) not in {Path(pin) for pin in pins} for path in reports):
            raise ValueError("frozen report roster changed: " + name)


def _walk(root):
    root = _path(root)
    if not root.is_dir():
        raise ValueError("history root is not a directory: " + str(root))
    result = []
    def visit(folder):
        before = folder.stat()
        with os.scandir(folder) as entries:
            children = sorted(entries, key=lambda e: e.name)
        result.append((str(folder), "directory", before.st_mtime_ns, before.st_ctime_ns))
        for entry in children:
            path = Path(entry.path)
            if entry.is_symlink() or (hasattr(entry, "is_junction") and entry.is_junction()):
                raise ValueError("redirected history entry: " + str(path))
            if entry.is_dir(follow_symlinks=False):
                visit(path)
            elif entry.is_file(follow_symlinks=False):
                stat = entry.stat(follow_symlinks=False)
                result.append((str(path), "file", stat.st_size, stat.st_mtime_ns, stat.st_ctime_ns))
            else:
                raise ValueError("unsupported history entry: " + str(path))
    visit(root)
    return tuple(result)


def _case(value):
    if not isinstance(value, dict) or not isinstance(value.get("recipe"), str) or not isinstance(value.get("parameters"), dict):
        raise ValueError("history case is missing or malformed")
    return ControlTokens(value)


def _selection(value):
    if not isinstance(value, dict) or value.get("schema_version") != 1 or not isinstance(value.get("batches"), dict):
        raise ValueError("unsupported prior selection")
    tokens = set()
    for batch in value["batches"].values():
        if not isinstance(batch, dict):
            raise ValueError("malformed prior selection batch")
        for item in batch.values():
            listed = item["tokens"]
            if not isinstance(listed, list) or any(not isinstance(t, str) or not CASE_TOKEN.fullmatch(t) for t in listed):
                raise ValueError("malformed prior selection tokens")
            if not _case(item["selection"]["case"]).issubset(listed):
                raise ValueError("prior selection omitted case tokens")
            tokens.update(listed)
    return tokens


def _inventory(roots, selections):
    tokens, fingerprints, anchors, native_anchors, archives = set(), {}, {}, set(), []
    for root in roots:
        root = _path(root)
        listing = _walk(root)
        fingerprints[str(root)] = listing
        for name, kind, *_ in listing:
            if kind != "file":
                continue
            path = Path(name)
            lower = path.name.lower()
            if lower == "owner.sqlite3" and path.parent.name.lower() == "progresscapture":
                with closing(sqlite3.connect(path.as_uri() + "?mode=ro", uri=True, timeout=0, isolation_level=None)) as owner:
                    owner.execute("begin")
                    owner.execute("select count(*) from sqlite_master").fetchone()
                    owner.execute("commit")
            if (path.suffix.lower() in NATIVE_EXTENSIONS and not path.name.startswith("~$")) or lower == "receipt.json":
                archives.append((root, path))
            elif lower == "selection.json":
                raw = _read(path)
                fingerprints[str(path)] = sha256(raw).hexdigest()
                tokens.update(_selection(json.loads(raw)))
            elif lower in CASE_FILES or (lower.endswith(".json") and HASH.fullmatch(lower[:-5])):
                raw = _read(path)
                fingerprints[str(path)] = sha256(raw).hexdigest()
                value = json.loads(raw)
                if lower in ("configuredcase.json", "inputcase.json"):
                    cases = [value]
                elif lower == "admission.json" or HASH.fullmatch(lower[:-5]):
                    cases = [value["case"], value["normalized"], value["request"]["case"]]
                else:
                    cases = [value["case"]]
                for case in cases:
                    tokens.update(_case(case))
                if len(cases) > 1 and len({CaseToken(case) for case in cases}) != 1:
                    raise ValueError("capture claim cases disagree: " + str(path))
                if lower in ("configuredcase.json", "inputcase.json"):
                    anchors.setdefault(path.parent, set()).add(value["recipe"])
                elif lower in ("admission.json", "report.json", "progresscapturerequest.json"):
                    native_anchors.add(path.parent / "Native")
    for root, archive in archives:
        # The oracle writes archives beside the case or inside that case's own recipe folder.
        owned = any(archive.parent == case or any(archive.is_relative_to(case / recipe) for recipe in recipes)
                    for case, recipes in anchors.items())
        if not owned and not any(archive.is_relative_to(native) for native in native_anchors):
            raise ValueError("native archive lacks an attributable case: " + str(archive))
    for path in selections:
        path = _path(path)
        raw = _read(path)
        tokens.update(_selection(json.loads(raw)))
        fingerprints[str(path)] = sha256(raw).hexdigest()
    return tokens, fingerprints


def Gather(store, baseline, snapshot_path, snapshot_sha256, *, capture_roots, archive_roots, selections):
    """Return an inventory or a hold. Roots and selections must be the complete trusted history roster."""
    try:
        if not isinstance(baseline, str) or not isinstance(snapshot_sha256, str) or not HASH.fullmatch(baseline) or not HASH.fullmatch(snapshot_sha256):
            raise ValueError("baseline and snapshot require SHA-256 pins")
        if store is None or snapshot_path is None:
            raise ValueError("exposure store and snapshot paths are required")
        if not capture_roots or not archive_roots or selections is None:
            raise ValueError("complete capture, archive and prior selection rosters required")
        roots = [*capture_roots, *archive_roots]
        store = _path(store)
        snapshot_path = _path(snapshot_path)
        snapshot_raw = _read(snapshot_path)
        if sha256(snapshot_raw).hexdigest() != snapshot_sha256:
            raise ValueError("owner snapshot changed")
        header = _read(store)[:20]
        if len(header) < 20 or header[:16] != b"SQLite format 3\x00":
            raise ValueError("invalid exposure database header")
        wal = Path(str(store) + "-wal")
        shm = Path(str(store) + "-shm")
        if header[18] == 2 and _exists(wal) != _exists(shm):
            raise ValueError("incomplete WAL sidecars")
        if any(path.is_symlink() for path in (wal, shm, Path(str(store) + "-journal"))):
            raise ValueError("redirected exposure sidecar")
        if _exists(Path(str(store) + "-journal")):
            raise ValueError("exposure journal requires recovery")
        _lock_check(store)
        before = _db_files(store)
        # A clean, closed WAL database has no sidecars. Immutable prevents SQLite
        # creating them; the file and sidecar inventory is checked again afterwards.
        immutable = header[18] == 2 and not _exists(wal)
        uri = store.as_uri() + "?mode=ro" + ("&immutable=1" if immutable else "")
        with closing(sqlite3.connect(uri, uri=True, timeout=0, isolation_level=None)) as db:
            db.execute("pragma query_only=on")
            db.execute("begin")
            version = db.execute("pragma data_version").fetchone()[0]
            tokens, record = _store(db, baseline, snapshot_sha256)
            if any(Path(name) == store for name in (*record.get("pins", {}), *record.get("gate", {}))):
                raise ValueError("store cannot also be a frozen input file")
            _frozen_inputs(record, snapshot_path, snapshot_sha256, roots)
            extra, fingerprints = _inventory(roots, selections)
            tokens.update(extra)
            db.execute("commit")
            if db.execute("pragma data_version").fetchone()[0] != version:
                raise ValueError("exposure store changed during read")
        _lock_check(store)
        if _db_files(store) != before:
            raise ValueError("exposure store changed during read")
        _frozen_inputs(record, snapshot_path, snapshot_sha256, roots)
        extra_after, fingerprints_after = _inventory(roots, selections)
        if extra_after != extra or fingerprints_after != fingerprints or _read(snapshot_path) != snapshot_raw:
            raise ValueError("history changed during read")
        _lock_check(store)
        if _db_files(store) != before:
            raise ValueError("exposure store changed during read")
        return dict(status="complete", tokens=sorted(tokens), reason=None, snapshot_sha256=snapshot_sha256,
                    baseline=baseline, capture_authorized=False)
    except (OSError, sqlite3.Error, ValueError, KeyError, TypeError, AttributeError, OverflowError, RecursionError) as error:
        return dict(status="held", tokens=None, reason=str(error) or type(error).__name__, capture_authorized=False)


def RequireComplete(history):
    if history.get("status") != "complete":
        raise ValueError("independence held: " + str(history.get("reason", "unknown history")))
    return set(history["tokens"])
