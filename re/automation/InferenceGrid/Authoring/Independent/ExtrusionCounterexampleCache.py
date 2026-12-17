# SPDX-License-Identifier: MIT
"""Retain completed no-progress extrusion discovery receipts across processes."""
from contextlib import closing
from hashlib import sha256
import json
from pathlib import Path
import re
import sqlite3
import stat

from ExtrusionCounterexamples import SelectCounterexamples, TokenDigest
from ReplayRetained import SourceKey
from Records import digest


def RequestKey(groups, comparisons, models, build, training, excluded, revision, reader, snapshot):
    if (not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", revision)
            or not re.fullmatch(r"[a-f0-9]{40}|[a-f0-9]{64}", reader)
            or not re.fullmatch(r"[a-f0-9]{64}", snapshot)):
        raise ValueError("invalid extrusion cache revision or snapshot")
    observations = {
        recipe: digest(dict(findings=entry["findings"], comparison=entry.get("comparison")))
        for recipe, entry in comparisons.items()
    }
    sources = {
        digest([row[2]["case"]["recipe"], *SourceKey(row)])
        for rows in groups.values() for row in rows
        if row[2]["case"]["recipe"] in comparisons
    }
    return digest(dict(
        version=1, revision=revision, reader=reader, snapshot=snapshot, build=build,
        observations=observations, models=TokenDigest(digest(model) for model in models),
        sources=TokenDigest(sources), training=TokenDigest(training), excluded=TokenDigest(excluded),
    ))


def CachePath(directory):
    folder = Path(directory)
    if not folder.is_absolute() or folder.resolve() != folder:
        raise ValueError("extrusion cache requires a direct absolute directory")
    folder.mkdir(exist_ok=True)
    if folder.resolve(strict=True) != folder:
        raise ValueError("redirected extrusion cache directory")
    path = folder / "ExtrusionCounterexamples.sqlite3"
    for candidate in (path, path.with_suffix(".sqlite3-journal"),
                      path.with_suffix(".sqlite3-wal"), path.with_suffix(".sqlite3-shm")):
        try:
            metadata = candidate.lstat()
        except FileNotFoundError:
            continue
        if (not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1
                or getattr(metadata, "st_file_attributes", 0) & 0x400):
            raise ValueError("redirected extrusion cache file")
    return path


def LoadReceipt(db, identity, training, excluded):
    row = db.execute("SELECT payload, hash FROM exhaustion WHERE identity=?", (identity,)).fetchone()
    if row is None:
        return None
    raw, pin = row
    if type(raw) is not bytes or len(raw) > 16 * 1024 * 1024 or sha256(raw).hexdigest() != pin:
        raise ValueError("extrusion cache receipt hash mismatch")
    receipt = json.loads(raw)
    if (not isinstance(receipt, dict) or set(receipt) != {
            "identity", "input", "status", "progress", "examined_tokens"
    } or receipt["identity"] != identity or receipt["status"] != "no_progress"
            or type(receipt["progress"]) is not int or receipt["progress"] != 0
            or not isinstance(receipt["input"], str) or not re.fullmatch(r"[a-f0-9]{64}", receipt["input"])):
        raise ValueError("invalid extrusion cache receipt")
    examined = receipt["examined_tokens"]
    if (not isinstance(examined, list) or not all(isinstance(t, str) for t in examined)
            or sorted(set(examined)) != examined
            or not set(examined) <= training or not excluded.isdisjoint(examined)):
        raise ValueError("extrusion cache receipt overlaps excluded or unowned evidence")
    return receipt


def StoreReceipt(db, identity, report, training, excluded):
    receipt = {key: report[key] for key in ("input", "status", "progress", "examined_tokens")}
    receipt["identity"] = identity
    payload = json.dumps(receipt, sort_keys=True, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(payload) > 16 * 1024 * 1024:
        raise ValueError("extrusion cache receipt exceeds 16 MiB")
    db.execute("INSERT OR IGNORE INTO exhaustion VALUES (?, ?, ?)",
               (identity, payload, sha256(payload).hexdigest()))
    if LoadReceipt(db, identity, training, excluded) != receipt:
        raise ValueError("conflicting extrusion exhaustion receipts")


def CachedSelectCounterexamples(groups, comparisons, models, build, training_tokens, *,
                               directory, revision, snapshot, reader_revision=None,
                               excluded_tokens=(), previous=None):
    models = tuple(models)
    training = frozenset(training_tokens)
    excluded = frozenset(excluded_tokens)
    identity = RequestKey(groups, comparisons, models, build, training, excluded,
                          revision, reader_revision or revision, snapshot)
    path = CachePath(directory)
    with closing(sqlite3.connect(path, isolation_level=None)) as db:
        db.execute("CREATE TABLE IF NOT EXISTS exhaustion "
                   "(identity TEXT PRIMARY KEY NOT NULL, payload BLOB NOT NULL, hash TEXT NOT NULL)")
        cached = LoadReceipt(db, identity, training, excluded)
        if (cached and previous and previous.get("input") == cached["input"]
                and previous.get("examined_tokens") != cached["examined_tokens"]):
            raise ValueError("conflicting prior extrusion exhaustion receipt")
        result = SelectCounterexamples(groups, comparisons, models, build, training,
                                       excluded_tokens=excluded, previous=cached or previous)
        if cached and result["status"] != "unchanged_no_progress":
            raise ValueError("extrusion cache selector input changed under a fixed request")
        if result["status"] == "no_progress":
            StoreReceipt(db, identity, result, training, excluded)
            disposition = "stored"
        else:
            disposition = "hit" if cached else "miss"
    result["cache"] = dict(identity=identity, status=disposition)
    return result
