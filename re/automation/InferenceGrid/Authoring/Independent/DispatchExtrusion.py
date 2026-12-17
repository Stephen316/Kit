# SPDX-License-Identifier: MIT
"""Spend durable pair capture slots through the existing native owner."""
import json
import os
import sqlite3
from hashlib import sha256
from pathlib import Path

from PrepareExtrusionCapture import Prepare
from ProgressCapture import Capture, Read, ValidReport


def Dispatch(profile, intent_path, intent_sha256, proof_path, proof_sha256, check_owner):
    if not isinstance(intent_sha256, str) or len(intent_sha256) != 64 or set(intent_sha256) - set('0123456789abcdef'):
        raise ValueError('invalid intent digest')
    root = Path(profile['directory']).absolute()
    if root.resolve(strict=True) != root or not root.is_dir():
        raise ValueError('capture allowance directory redirected')
    config = Path(profile['config']).resolve(strict=True)
    settings = Read(config, profile['sha256'])
    budget = profile['capture_budget']
    if type(budget) is not int or budget < 0:
        raise ValueError('invalid fixed capture budget')
    policy = dict(config=str(config), config_sha256=profile['sha256'], capture_budget=budget)
    marker = root/'Allowance.json'
    ledger = root/'Allowance.sqlite3'
    if not marker.exists():
        if any(root.iterdir()):
            raise ValueError('capture allowance requires an empty directory on initialization')
        fd = os.open(marker, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        with os.fdopen(fd, 'w', encoding='utf-8') as stream:
            json.dump(policy, stream, sort_keys=True)
            stream.flush()
            os.fsync(stream.fileno())
        db = sqlite3.connect(ledger, timeout=10, isolation_level=None)
        db.execute('CREATE TABLE attempts (identity TEXT PRIMARY KEY, intent TEXT NOT NULL, case_index INTEGER NOT NULL, request TEXT NOT NULL, folder TEXT NOT NULL, state TEXT NOT NULL)')
        db.close()
    if marker.is_symlink() or ledger.is_symlink() or not ledger.exists() or Read(marker) != policy:
        raise ValueError('capture allowance changed or ledger missing')
    db = sqlite3.connect(ledger, timeout=10, isolation_level=None)
    try:
        used = db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0]
        if used > budget:
            raise ValueError('capture allowance exceeded')
        prepared = Prepare(intent_path, intent_sha256, proof_path, proof_sha256,
                           config, profile['sha256'], min(2,budget-used), check_owner)
        pair = root/intent_sha256
        if pair.exists() and (pair.is_symlink() or pair.resolve(strict=True) != pair):
            raise ValueError('capture pair directory redirected')
        if not pair.exists():
            pair.mkdir()
        receipts = []
        for index, item in enumerate(prepared['requests']):
            request = item['request']
            serialized = json.dumps(request, sort_keys=True, separators=(',', ':'), allow_nan=False)
            folder = pair/str(index)
            db.execute('BEGIN IMMEDIATE')
            try:
                row = db.execute('SELECT intent, case_index, request, folder, state FROM attempts WHERE identity=?',
                                 (item['identity'],)).fetchone()
                if row:
                    if row[:4] != (intent_sha256, index, serialized, str(folder)):
                        raise ValueError('capture slot belongs to another request')
                    db.execute('COMMIT')
                    if row[4] != 'sealed':
                        raise ValueError('capture attempt interrupted or failed; owner recovery required')
                    admission = Read(folder/'Admission.json')
                    if (admission['request'] != request or admission['revision'] != settings['capture_revision']
                            or admission['host_sha256'] != settings['host_sha256']):
                        raise ValueError('sealed admission changed')
                    report = ValidReport(Read(folder/'Report.json'), folder, admission['normalized'])
                    receipts.append(dict(index=index, state='sealed', report_sha256=sha256((folder/'Report.json').read_bytes()).hexdigest()))
                    continue
                if item['existing_claim']:
                    raise ValueError('native claim has no allowance record')
                if folder.exists() or folder.is_symlink():
                    raise ValueError('unrecorded capture folder')
                if db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0] >= budget:
                    raise ValueError('capture allowance exhausted')
                db.execute('INSERT INTO attempts VALUES (?,?,?,?,?,?)',
                           (item['identity'], intent_sha256, index, serialized, str(folder), 'started'))
                db.execute('COMMIT')
            except BaseException:
                if db.in_transaction:
                    db.execute('ROLLBACK')
                raise
            folder.mkdir()
            report = Capture(config, folder, request)
            raw = (folder/'Report.json').read_bytes()
            if json.loads(raw) != report:
                raise ValueError('capture report changed before sealing')
            db.execute('UPDATE attempts SET state=? WHERE identity=? AND state=?',
                       ('sealed', item['identity'], 'started'))
            receipts.append(dict(index=index, state='sealed', report_sha256=sha256(raw).hexdigest()))
        return dict(status='sealed', intent_sha256=intent_sha256, receipts=receipts,
                    capture_budget=budget, slots_used=db.execute('SELECT COUNT(*) FROM attempts').fetchone()[0])
    finally:
        db.close()
