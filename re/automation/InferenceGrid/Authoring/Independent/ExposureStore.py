# SPDX-License-Identifier: LicenseRef-PolyForm-Strict-1.0.0
# SPDX-FileCopyrightText: Copyright (c) 2026 Odin Glynn-Martin, Stephen Harcourt, James Harcourt
#
# This SPDX license identifier and copyright notice must not be
# removed, altered, or obscured. Doing so is a material breach of
# the PolyForm Strict License 1.0.0 and voids all licenses granted
# to you under it immediately and permanently.

import json
import sqlite3

from OperationFields import Require
from Records import digest


# persistent exposure survives rule revisions and failed verifier processes
class ExposureStore:
    def __init__(self, path):
        self.db = sqlite3.connect(path, timeout=0, isolation_level=None)
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.execute("CREATE TABLE IF NOT EXISTS exposure (worker TEXT, token TEXT, owner TEXT, PRIMARY KEY(worker, token))")
        self.db.execute("CREATE TABLE IF NOT EXISTS frozen (identity TEXT PRIMARY KEY, payload TEXT NOT NULL)")
        self.db.execute("CREATE TABLE IF NOT EXISTS refused (baseline TEXT, slot TEXT, reason TEXT, PRIMARY KEY(baseline, slot))")

    def close(self):
        self.db.close()

    def Freeze(self, record, exposures):
        identity = digest(record)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            self.db.execute("INSERT OR IGNORE INTO frozen VALUES (?, ?)",
                            (identity, json.dumps(record, sort_keys=True, allow_nan=False)))
            for worker, tokens in exposures.items():
                self.db.executemany("INSERT INTO exposure VALUES (?, ?, 'training') "
                                    "ON CONFLICT(worker, token) DO UPDATE SET owner='training'",
                                    [(worker, token) for token in tokens])
            self.db.execute("COMMIT")
        except BaseException:
            self.db.execute("ROLLBACK")
            raise
        return identity

    def Frozen(self, identity):
        row = self.db.execute("SELECT payload FROM frozen WHERE identity=?", (identity,)).fetchone()
        Require(row is not None, "unknown frozen baseline")
        record = json.loads(row[0])
        Require(digest(record) == identity, "frozen baseline changed")
        return record

    def Reserve(self, worker, tokens, owner, *, all_or_none=False):
        tokens = tuple(tokens)
        self.db.execute("BEGIN IMMEDIATE")
        try:
            conflicts = []
            for token in tokens:
                row = self.db.execute("SELECT owner FROM exposure WHERE worker=? AND token=?",
                                      (worker, token)).fetchone()
                if row is not None and row[0] != owner:
                    conflicts.append(token)
            if conflicts and all_or_none:
                self.db.execute("ROLLBACK")
                return conflicts
            self.db.executemany("INSERT OR IGNORE INTO exposure VALUES (?, ?, ?)",
                                [(worker, token, owner) for token in tokens])
            self.db.execute("COMMIT")
            return conflicts
        except BaseException:
            self.db.execute("ROLLBACK")
            raise

    def Refuse(self, baseline, slot, reason):
        self.db.execute("INSERT OR IGNORE INTO refused VALUES (?, ?, ?)", (baseline, slot, reason))

    def Refusal(self, baseline, slot):
        row = self.db.execute("SELECT reason FROM refused WHERE baseline=? AND slot=?", (baseline, slot)).fetchone()
        return None if row is None else row[0]

    def CheckOwner(self, worker, tokens, owner):
        Require(all(self.db.execute("SELECT owner FROM exposure WHERE worker=? AND token=?",
                                   (worker, token)).fetchone() == (owner,) for token in tokens),
                "validation evidence was subsequently exposed")
