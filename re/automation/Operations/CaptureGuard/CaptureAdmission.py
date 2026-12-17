import hashlib
import json
import pathlib
import sqlite3


def Snapshot(run):
    run = pathlib.Path(run).resolve()
    database = run / 'Store/ledger.sqlite3'
    connection=sqlite3.connect(database.as_uri() + '?mode=ro', uri=True, timeout=3)
    try:
        completed = connection.execute("SELECT id,result,definition FROM jobs WHERE kind='capture.catalogue.solidworks.batch' AND state='completed' ORDER BY id").fetchall()
        pending = connection.execute("SELECT id FROM jobs WHERE kind='capture.catalogue.solidworks.batch' AND state IN ('queued','running','waiting_application') ORDER BY id").fetchall()
        opened = connection.execute('SELECT COUNT(*) FROM attempts WHERE ended IS NULL').fetchone()[0]
    finally:
        connection.close()
    return dict(completed=completed, pending=[row[0] for row in pending], open_attempts=opened)


def Token(snapshot):
    return hashlib.sha256(json.dumps([(row[0], row[1]) for row in snapshot['completed']], separators=(',', ':')).encode()).hexdigest()


def Admission(run):
    path = pathlib.Path(run) / 'CaptureAdmission.json'
    if not path.exists():
        return 'unmanaged'
    try:
        record = json.loads(path.read_bytes())
        if record['status'] != 'capture':
            return record['status']
        return 'capture' if record['token'] == Token(Snapshot(run)) else 'boundary'
    except (OSError, ValueError, KeyError, TypeError, sqlite3.Error):
        return 'boundary'


def Publish(run, status, snapshot, reason, held_jobs=None):
    path = pathlib.Path(run) / 'CaptureAdmission.json'
    temporary = path.with_suffix('.next.json')
    temporary.write_text(json.dumps(dict(schema_version=1, status=status, token=Token(snapshot), reason=reason, held_jobs=held_jobs or {}), indent=2))
    temporary.replace(path)


def ReadObject(run, pin):
    if not isinstance(pin, str) or len(pin) != 64 or any(char not in '0123456789abcdef' for char in pin):
        raise ValueError('invalid capture object pin')
    path = pathlib.Path(run) / 'Store/objects' / pin[:2] / pin
    if path.resolve(strict=True) != path.absolute() or any(parent.is_symlink() or parent.is_junction() for parent in (path, *path.parents)):
        raise ValueError('capture evidence escapes its owned store')
    raw = path.read_bytes()
    if hashlib.sha256(raw).hexdigest() != pin:
        raise ValueError('capture evidence hash changed')
    return json.loads(raw)


def Reports(run, snapshot):
    for job, result_pin, definition in snapshot['completed']:
        result = ReadObject(run, result_pin)
        report_pin = result['output_artifacts']['report']['sha256']
        report = ReadObject(run, report_pin)
        yield dict(job=job, result=result_pin, report=report_pin, source=json.loads(definition)['tool_version'], cases=report['cases'])
