# SPDX-License-Identifier: MIT
"""Local pre-capture reservations against a read-only exposure registry."""
import json
import sqlite3
from hashlib import sha256
from pathlib import Path

from CaseEvidence import ControlTokens
from Records import digest


class ExtrusionReservations:
    def __init__(self, ledger, registry):
        ledger = Path(ledger).absolute()
        registry = Path(registry).resolve(strict=True)
        if ledger == registry or ledger.parent.resolve(strict=True) != ledger.parent or ledger.is_symlink():
            raise ValueError('invalid reservation ledger')
        self.registry = sqlite3.connect(registry.as_uri() + '?mode=ro', uri=True, isolation_level=None)
        self.db = sqlite3.connect(ledger, isolation_level=None, timeout=10)
        self.db.execute('CREATE TABLE IF NOT EXISTS intents (id TEXT PRIMARY KEY, payload BLOB NOT NULL)')
        self.db.execute('CREATE TABLE IF NOT EXISTS claims (token TEXT PRIMARY KEY, intent TEXT NOT NULL, case_index INTEGER NOT NULL)')

    def close(self):
        self.db.close()
        self.registry.close()

    def _exposure(self, intent):
        row = self.registry.execute('SELECT payload FROM frozen WHERE identity=?', (intent['pins']['baseline'],)).fetchone()
        if row is None or digest(json.loads(row[0])) != intent['pins']['baseline']:
            raise ValueError('missing or altered exposure baseline')
        from ExtrusionCounterexamples import TokenDigest
        current = {r[0] for r in self.registry.execute('SELECT DISTINCT token FROM exposure')}
        expected = intent["source_pins"].get("registry_exposure")
        if expected is not None:
            if TokenDigest(current)!=expected or not current.issubset(intent["exclusion_tokens"]):
                raise ValueError("registry exposure changed")
            return set(intent["exclusion_tokens"])
        return current

    def prior_revision(self, cases):
        owners=set()
        for index,item in enumerate(cases):
            for token in ControlTokens(item["selection"]["case"]):
                row=self.db.execute("SELECT intent,case_index FROM claims WHERE token=?",(token,)).fetchone()
                if row is not None:
                    if row[1]!=index:
                        raise ValueError("different reserved case position")
                    owners.add(row[0])
        if not owners:
            return None
        if len(owners)!=1:
            raise ValueError("mixed validation reservations")
        pin,=owners
        row=self.db.execute("SELECT payload FROM intents WHERE id=?",(pin,)).fetchone()
        if row is None or sha256(row[0]).hexdigest()!=pin:
            raise ValueError("damaged prior validation intent")
        intent=json.loads(row[0])
        if intent["cases"]!=cases:
            raise ValueError("different prior validation controls")
        return intent["pins"]["revision"],pin

    def reserve(self, path, pin):
        raw = Path(path).read_bytes()
        if sha256(raw).hexdigest() != pin:
            raise ValueError('intent digest mismatch')
        intent = json.loads(raw)
        if intent['model_sha256'] != digest(intent['model']) or len(intent['cases']) != 2:
            raise ValueError('invalid intent')
        cases = []
        for item in intent['cases']:
            tokens = ControlTokens(item['selection']['case'])
            if tokens != set(item['tokens']) or not tokens:
                raise ValueError('invalid planned case')
            cases.append(tokens)
        if not cases[0].isdisjoint(cases[1]):
            raise ValueError('overlapping planned cases')
        self.registry.execute('BEGIN')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            exposed = self._exposure(intent)
            if exposed != set(intent['exclusion_tokens']) or not exposed.isdisjoint(cases[0] | cases[1]):
                raise ValueError('exposure snapshot changed or overlaps reservation')
            existing = self.db.execute('SELECT payload FROM intents WHERE id=?', (pin,)).fetchone()
            if existing is not None and existing[0] != raw:
                raise ValueError('changed reservation')
            self.db.execute('INSERT OR IGNORE INTO intents VALUES (?,?)', (pin, raw))
            for index, tokens in enumerate(cases):
                for token in tokens:
                    claim = self.db.execute('SELECT intent, case_index FROM claims WHERE token=?', (token,)).fetchone()
                    if claim is not None and claim != (pin, index):
                        raise ValueError('case already reserved')
                    self.db.execute('INSERT OR IGNORE INTO claims VALUES (?,?,?)', (token, pin, index))
            self.db.execute('COMMIT')
            self.registry.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK')
            self.registry.execute('ROLLBACK')
            raise
        return dict(intent_sha256=pin, status='reserved_inactive', capture_authorized=False)

    def admit(self, pin, index, tokens):
        if index not in (0, 1) or not isinstance(tokens, set):
            raise ValueError('invalid evidence reservation')
        self.registry.execute('BEGIN')
        self.db.execute('BEGIN IMMEDIATE')
        try:
            row = self.db.execute('SELECT payload FROM intents WHERE id=?', (pin,)).fetchone()
            if row is None or sha256(row[0]).hexdigest() != pin:
                raise ValueError('intent was not reserved before capture')
            intent = json.loads(row[0])
            planned = set(intent['cases'][index]['tokens'])
            if not planned.issubset(tokens) or not self._exposure(intent).isdisjoint(tokens):
                raise ValueError('evidence overlaps live exposure or reservation is incomplete')
            for token in tokens:
                claim = self.db.execute('SELECT intent, case_index FROM claims WHERE token=?', (token,)).fetchone()
                if claim is not None and claim != (pin, index):
                    raise ValueError('evidence already claimed')
                self.db.execute('INSERT OR IGNORE INTO claims VALUES (?,?,?)', (token, pin, index))
            self.db.execute('COMMIT')
            self.registry.execute('COMMIT')
        except BaseException:
            self.db.execute('ROLLBACK')
            self.registry.execute('ROLLBACK')
            raise

    def check_owner(self, pin, tokens):
        row = self.db.execute('SELECT payload FROM intents WHERE id=?', (pin,)).fetchone()
        if row is None or sha256(row[0]).hexdigest() != pin or not tokens:
            raise ValueError('unknown reservation')
        if not self._exposure(json.loads(row[0])).isdisjoint(tokens):
            raise ValueError('evidence subsequently exposed')
        owners = {self.db.execute('SELECT intent, case_index FROM claims WHERE token=?', (t,)).fetchone() for t in tokens}
        if len(owners) != 1 or None in owners or next(iter(owners))[0] != pin:
            raise ValueError('evidence ownership lost')
