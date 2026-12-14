# SPDX-License-Identifier: MIT
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
import json
import sqlite3
import tempfile
from pathlib import Path
from time import time

from Artifacts import Artifacts
from Records import canonical, digest, read_record


def InitializeRecovery(db):
    for statement in (
        Path(__file__).with_name("Schema.sql").read_text(encoding="utf-8").split(";")
    ):
        if statement.strip():
            db.execute(statement)


def PutBytes(objects, source):
    with tempfile.NamedTemporaryFile(dir=objects.objects, delete=False) as staged:
        staged.write(source)
        staged_path = Path(staged.name)
    try:
        return objects.put_file(staged_path)
    finally:
        staged_path.unlink()


class RecoveryStore:
    def __init__(self, root):
        self.root = Path(root).resolve(strict=True)
        database = self.root / "ledger.sqlite3"
        if database.is_symlink() or not database.is_file():
            raise ValueError(
                "failure recovery requires an existing research controller store"
            )
        self.objects = Artifacts(self.root, create=False)
        self.db = sqlite3.connect(database, timeout=30, isolation_level=None)
        self.db.row_factory = sqlite3.Row
        if not self.db.execute(
            "SELECT 1 FROM sqlite_master WHERE name='failure_cache'"
        ).fetchone():
            self.db.close()
            raise ValueError("controller store has not initialized failure recovery")

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.db.close()

    def get(self, key):
        row = self.db.execute(
            "SELECT artifact FROM failure_cache WHERE cache_key=?", (key,)
        ).fetchone()
        if row is None:
            return None
        self.objects.verify(row["artifact"])
        value = read_record(self.objects.path(row["artifact"]))
        if value.get("cache_key") != key or value.get("schema") != 1:
            raise ValueError("cached failure artifact identity differs")
        return value

    def put(self, key, stage, revision, input_hash, value):
        record = {
            "schema": 1,
            "cache_key": key,
            "stage": stage,
            "revision": revision,
            "input_sha256": input_hash,
            **value,
        }
        artifact = self.objects.put_record(record)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            previous = self.db.execute(
                "SELECT artifact FROM failure_cache WHERE cache_key=?", (key,)
            ).fetchone()
            if previous is not None:
                self.objects.verify(previous["artifact"])
                prior = read_record(self.objects.path(previous["artifact"]))
                if prior["payload"] != record["payload"]:
                    raise ValueError(
                        "same decode cache key produced different deterministic payloads"
                    )
            else:
                self.db.execute(
                    "INSERT INTO failure_cache VALUES (?,?,?,?,?,?)",
                    (key, stage, revision, input_hash, artifact, time()),
                )
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        return record

    def occurrence(self, signature, identity, source, details, seconds, saved=0):
        if not isinstance(signature, dict) or set(signature) != {
            "stage",
            "error",
            "native_code",
            "feature_family",
            "validator_revision",
            "provenance",
        }:
            raise ValueError("failure cluster signature lacks its typed boundary")
        cluster = digest(signature)
        input_hash = PutBytes(self.objects, source)
        details_hash = PutBytes(
            self.objects,
            json.dumps(
                details, sort_keys=True, ensure_ascii=False, allow_nan=False
            ).encode("utf-8"),
        )
        record = {
            "schema": 1,
            "cluster": cluster,
            "signature": signature,
            "identity": identity,
            "input_sha256": input_hash,
            "input_bytes": len(source),
            "details_sha256": details_hash,
            "seconds": seconds,
            "saved_seconds": saved,
            "state": "unresolved",
            "portable_complete": False,
            "native_acceptance": "not_established",
        }
        artifact = self.objects.put_record(record)
        key = digest([identity, cluster, input_hash])
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.execute(
                "INSERT OR IGNORE INTO failure_occurrences VALUES (?,?,?,?,?,?,?,?)",
                (
                    key,
                    cluster,
                    artifact,
                    input_hash,
                    len(source),
                    seconds,
                    saved,
                    time(),
                ),
            )
            self.db.execute(
                "INSERT INTO failure_clusters VALUES (?,?,'open',?,?) ON CONFLICT(cluster) DO UPDATE SET representative=CASE WHEN excluded.representative_bytes<representative_bytes THEN excluded.representative ELSE representative END,representative_bytes=MIN(representative_bytes,excluded.representative_bytes)",
                (cluster, canonical(signature), artifact, len(source)),
            )
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        return cluster

    def clusters(self):
        rows = self.db.execute(
            "SELECT c.*,COUNT(o.occurrence) occurrences,COUNT(DISTINCT o.input_sha256) unique_inputs,SUM(o.seconds) compute_seconds,SUM(o.saved_seconds) saved_seconds FROM failure_clusters c JOIN failure_occurrences o USING(cluster) GROUP BY c.cluster ORDER BY compute_seconds DESC,occurrences DESC,c.cluster"
        ).fetchall()
        return [
            {
                **dict(row),
                "signature": json.loads(row["signature"]),
                "representative_kind": "smallest_observed_immutable_input",
                "repair_provider": "not_configured",
            }
            for row in rows
        ]


def SessionRecovery(session, packet):
    root = packet.get("failure_store")
    if root is None:
        return None
    session = Path(session).resolve(strict=True)
    root = Path(root).resolve(strict=True)
    if (
        session.name != packet["session"]
        or session.parent.name != "sessions"
        or root != session.parents[2] / "Store"
    ):
        raise ValueError("decode cache must belong to its supervised research run")
    result = RecoveryStore(root)
    row = result.db.execute(
        "SELECT state,fingerprint,attempts,generation FROM jobs WHERE id=?",
        (packet["job"]["id"],),
    ).fetchone()
    if (
        row is None
        or row["state"] != "running"
        or (row["fingerprint"], row["attempts"], row["generation"])
        != (packet["fingerprint"], packet["attempt"], packet["generation"])
    ):
        result.db.close()
        raise ValueError("decode cache requires its exact active controller claim")
    return result
