import copy
import hashlib
import io
import json
import pathlib
import sqlite3
import sys
import zipfile

here = pathlib.Path(__file__).resolve().parent
sys.path[:0] = [str(here.parent), str(here.parents[2]), str(here.parents[4]/'src')]
from PassingSuccessor import ReadObject
from SeedNativeEvidence import verify_native, verify_bundle
from InferenceGrid.Authoring.SolidSources import ReadSolidPins


def refuse(label, operation):
    try:
        operation()
    except (ValueError, KeyError, FileNotFoundError, zipfile.BadZipFile):
        print('refused', label)
    else:
        raise AssertionError('accepted ' + label)


def replay(run, source, scratch):
    host = json.loads((run/'SolidWorksHost.json').read_bytes())
    db = sqlite3.connect((run/'Store/ledger.sqlite3').as_uri()+'?mode=ro', uri=True)
    try:
        jobs = db.execute("SELECT definition,result FROM jobs WHERE kind='capture.catalogue.solidworks.batch' AND state='completed'").fetchall()
    finally:
        db.close()
    for raw, pin in jobs:
        definition = json.loads(raw)
        result = ReadObject(run, pin)
        artifacts = result['output_artifacts']
        rows = ReadObject(run, artifacts['report']['sha256'])['cases']
        if len(rows) < 2 or any('native_rejection' in row for row in rows):
            continue
        batch = ReadObject(run, definition['options']['cases_sha256'])['samples']
        pins = ReadSolidPins(definition['tool_version'], source)
        def verify(value):
            verify_native(run, source, host, pins, definition, batch, rows, value)
        verify(result)
        print('accepted', run.name, len(rows), pin)
        altered_rows = copy.deepcopy(rows)
        altered_rows[0]['measurements'] = {}
        refuse('changed case acceptance', lambda: verify_native(run, source, host, pins, definition, batch, altered_rows, result))
        wrong = copy.deepcopy(result)
        wrong['result']['records']['source_pins'] = pins[:-1]
        refuse('wrong source pins', lambda: verify(wrong))
        swapped = copy.deepcopy(result)
        swapped['output_artifacts']['bundle.0'] = artifacts['bundle.1']
        refuse('swapped case bundle', lambda: verify(swapped))
        descriptor = artifacts['bundle.0']
        archives = result['result']['records']['bundles']['bundle.0']
        key = descriptor['sha256']
        target = scratch/'Store/objects'/key[:2]/key
        target.parent.mkdir(parents=True)
        refuse('missing bundle', lambda: verify_bundle(scratch, descriptor, archives))
        original = (run/'Store/objects'/key[:2]/key).read_bytes()
        target.write_bytes(original)
        verify_bundle(scratch, descriptor, archives)
        target.write_bytes(original + b'changed')
        refuse('changed after initial acceptance', lambda: verify_bundle(scratch, descriptor, archives))
        empty = io.BytesIO()
        with zipfile.ZipFile(empty,'w'):
            pass
        data = empty.getvalue()
        key = hashlib.sha256(data).hexdigest()
        target = scratch/'Store/objects'/key[:2]/key
        target.parent.mkdir(exist_ok=True)
        target.write_bytes(data)
        refuse('empty archive with matching outer digest', lambda: verify_bundle(scratch, dict(sha256=key,size_bytes=len(data)), archives))
        return
    raise ValueError('no fully accepted historical batch')


if __name__ == '__main__':
    replay(*(pathlib.Path(arg).resolve() for arg in sys.argv[1:]))
